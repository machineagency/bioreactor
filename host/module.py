"""
module.py - Module abstraction with capability discovery
Represents a physical hardware module (XIAO ESP32S3)
"""

import json
import time
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


_LOCAL_ATTRS = frozenset({
    'system', 'port', 'timeout', 'module_id', 'module_name',
    'firmware_version', 'hardware_id', 'capabilities',
    'available_commands', 'available_actuators', 'available_sensors',
})


class Module:
    """Represents a physical hardware module.

    After initialization, sensor properties can be accessed directly
    if the module has exactly one sensor::

        mod.led = True
        mod.all_channels
    """

    def __init__(self, system, port):
        """Initialize module with auto-discovery.

        Args:
            system: Parent Bioreactor instance
            port: Serial port object
        """
        self.system = system
        self.port = port
        self.timeout = 5.0

        # Module properties (discovered from firmware)
        self.module_id = None
        self.module_name = "unknown"
        self.firmware_version = "unknown"
        self.hardware_id = "unknown"

        # Capabilities
        self.capabilities = {}
        self.available_commands = []
        self.available_actuators = []
        self.available_sensors = []
        
        # Wait for firmware to finish booting
        self._wait_for_ready()

        # Discover and generate methods
        self._discover()
        self._generate_methods()
        
        logger.info(f"Module {self.module_id} ({self.module_name}) initialized")
    
    def _wait_for_ready(self):
        """Wait for firmware to finish booting by draining startup output."""
        time.sleep(2)
        # Drain any boot messages
        while self.port.in_waiting > 0:
            self.port.readline()
            time.sleep(0.1)

    def _discover(self):
        """Discover module capabilities from firmware."""
        try:
            result = self.send_command('get_capabilities')
            
            if result.get('success'):
                caps = result.get('capabilities', {})
                self.capabilities = caps
                
                # Extract metadata
                meta = caps.get('metadata', {})
                self.module_id = meta.get('module_id')
                self.module_name = meta.get('module_name', 'unknown')
                self.firmware_version = meta.get('firmware_version', 'unknown')
                self.hardware_id = meta.get('board_id', 'unknown')
                
                # Extract capabilities
                self.available_commands = list(caps.get('commands', {}).keys())
                self.available_actuators = list(caps.get('actuators', {}).keys())
                self.available_sensors = list(caps.get('sensors', {}).keys())
                
                logger.info(f"Discovered {len(self.available_commands)} commands")
                logger.info(f"Actuators: {self.available_actuators}")
                logger.info(f"Sensors: {self.available_sensors}")
            else:
                logger.warning("Capability discovery failed")
                
        except Exception as e:
            logger.error(f"Discovery error: {e}")
    
    def _generate_methods(self):
        """Dynamically generate methods from commands."""
        for cmd in self.available_commands:
            if cmd == 'get_capabilities':
                continue  # Skip, we handle this specially
            
            cmd_info = self.capabilities.get('commands', {}).get(cmd, {})
            
            def make_method(command, info):
                def method(**kwargs):
                    return self.send_command(command, kwargs)
                
                # Add docstring
                params = info.get('params', {})
                desc = info.get('description', '')
                param_str = ', '.join(f"{k}: {v}" for k, v in params.items())
                method.__doc__ = f"{desc}\n\nParams: {param_str}"
                method.__name__ = command
                
                return method
            
            setattr(self, cmd, make_method(cmd, cmd_info))
    
    # -- Property proxy (for single-sensor modules) ----------------------------

    def _default_sensor(self):
        """Return the name of the sole sensor, or None."""
        if len(self.available_sensors) == 1:
            return self.available_sensors[0]
        return None

    def __getattr__(self, name):
        sensor = object.__getattribute__(self, '__dict__').get('available_sensors')
        port = object.__getattribute__(self, '__dict__').get('port')
        if sensor and len(sensor) == 1 and port and port.is_open:
            result = self.send_command(
                'get_property', {'sensor': sensor[0], 'property': name}
            )
            if result.get('success'):
                return result['value']
        raise AttributeError(f"'{type(self).__name__}' has no attribute '{name}'")

    def __setattr__(self, name, value):
        if (
            name in _LOCAL_ATTRS
            or name.startswith('_')
            or 'available_sensors' not in self.__dict__
            or not self.__dict__.get('available_sensors')
        ):
            super().__setattr__(name, value)
        else:
            sensors = self.__dict__['available_sensors']
            port = self.__dict__.get('port')
            if len(sensors) == 1 and port and port.is_open:
                result = self.send_command(
                    'set_property',
                    {'sensor': sensors[0], 'property': name, 'value': value},
                )
                if not result.get('success'):
                    raise AttributeError(
                        f"Failed to set '{name}': {result.get('error')}"
                    )
            else:
                super().__setattr__(name, value)

    # -- Command dispatch ------------------------------------------------------

    def send_command(self, command: str, params: Dict = None) -> Dict[str, Any]:
        """Send command to firmware via JSON-RPC.
        
        Args:
            command: Command name
            params: Command parameters
            
        Returns:
            Dict with result or error
        """
        if not self.port or not self.port.is_open:
            return {'success': False, 'error': 'Module not connected'}
        
        params = params or {}
        
        try:
            # Create JSON-RPC request
            request = {
                'jsonrpc': '2.0',
                'id': int(time.time() * 1000),
                'method': command,
                'params': params
            }
            
            # Send
            cmd_bytes = (json.dumps(request) + '\n').encode('utf-8')
            self.port.reset_output_buffer()
            self.port.reset_input_buffer()
            self.port.write(cmd_bytes)
            
            # Read response, skipping any non-JSON lines (boot output)
            start = time.time()
            response = None
            while time.time() - start < self.timeout:
                if self.port.in_waiting > 0:
                    response_line = self.port.readline()
                    response_str = response_line.decode('utf-8').strip()
                    if response_str.startswith('{'):
                        response = json.loads(response_str)
                        break
                time.sleep(0.01)

            if response is None:
                return {
                    'success': False,
                    'error': f'Timeout after {self.timeout}s'
                }
            
            # Handle JSON-RPC response
            if 'error' in response:
                return {
                    'success': False,
                    'error': response['error'].get('message', 'Unknown error')
                }
            
            result = response.get('result', {})
            return result
            
        except json.JSONDecodeError as e:
            return {'success': False, 'error': f'Invalid JSON: {e}'}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def is_connected(self) -> bool:
        """Check if module is connected."""
        return self.port is not None and self.port.is_open
    
    def disconnect(self):
        """Disconnect and cleanup."""
        # Stop all motors
        if 'stop_motor' in self.available_commands:
            try:
                self.send_command('stop_motor', {'motor': 'all'})
            except:
                pass
        
        # Close port
        if self.port:
            self.port.close()
            self.port = None
    
    def refresh(self):
        """Re-discover capabilities (after firmware update)."""
        self._discover()
        self._generate_methods()
    
    def __repr__(self):
        return (
            f"Module(id={self.module_id}, name='{self.module_name}', "
            f"fw='{self.firmware_version}')"
        )
