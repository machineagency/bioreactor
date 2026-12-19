"""
bioreactor.py - Main system manager
Manages connections to multiple bioreactor modules
"""

import logging
from typing import Dict, List, Optional
from serial.tools import list_ports
import serial

from .module import Module

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class Bioreactor:
    """Main system for managing bioreactor modules."""
    
    def __init__(self, experiment_name: str = "Unnamed Experiment"):
        """Initialize bioreactor system.
        
        Args:
            experiment_name: Name for this experiment
        """
        self.experiment_name = experiment_name
        self.baudrate = 115200
        self.modules: Dict[int, Module] = {}
        
        logger.info(f"Initialized bioreactor: {experiment_name}")
    
    def find_modules(self) -> List:
        """Find available XIAO ESP32S3 modules.
        
        Returns:
            List of serial port objects
        """
        all_ports = list_ports.comports()
        
        # Filter for Seeed/Espressif devices
        compatible = [
            p for p in all_ports
            if p.manufacturer and any(
                mfr in str(p.manufacturer)
                for mfr in ['Seeed', 'Espressif']
            )
        ]
        
        if not compatible:
            logger.warning("No compatible modules found")
            logger.info(f"All ports: {[p.device for p in all_ports]}")
        
        return compatible
    
    def scan(self) -> Dict[int, Module]:
        """Scan all ports and connect to discovered modules.

        Each module reports its own MODULE_ID from firmware.

        Returns:
            Dict of module_id -> Module
        """
        available = self.find_modules()
        if not available:
            logger.warning("No modules found during scan")
            return self.modules

        for port_info in available:
            port = port_info.device
            logger.info(f"Scanning {port}...")

            try:
                ser = serial.Serial(port, self.baudrate, timeout=2)
                ser.reset_input_buffer()
                ser.reset_output_buffer()
            except serial.SerialException as e:
                logger.warning(f"Failed to open {port}: {e}")
                continue

            try:
                module = Module(self, ser)

                if module.module_id is None:
                    logger.warning(
                        f"Module on {port} did not report an ID, skipping"
                    )
                    ser.close()
                    continue

                self.modules[module.module_id] = module
                logger.info(
                    f"Found module {module.module_id} "
                    f"({module.module_name}) on {port}"
                )

            except Exception as e:
                logger.warning(f"Failed to initialize module on {port}: {e}")
                ser.close()

        return self.modules
    
    def disconnect(self, module: Module):
        """Disconnect a module."""
        if module:
            logger.info(f"Disconnecting {module.module_name}")
            module.disconnect()
            
            # Remove from dict
            for key, val in list(self.modules.items()):
                if val == module:
                    del self.modules[key]
                    break
    
    def disconnect_all(self):
        """Disconnect all modules."""
        for module in list(self.modules.values()):
            self.disconnect(module)
    
    def get(self, module_id: int) -> Optional[Module]:
        """Get module by its firmware-defined ID."""
        return self.modules.get(module_id)
    
    def list_modules(self, check_alive: bool = True) -> List[str]:
        """Get list of connected modules.

        Args:
            check_alive: If True, prune disconnected modules first
        """
        if check_alive:
            stale = [
                mid for mid, mod in self.modules.items()
                if not mod.is_connected()
            ]
            for mid in stale:
                logger.info(f"Module {mid} is no longer connected, removing")
                del self.modules[mid]

        return [
            f"Module {mid}: {mod.module_name}"
            for mid, mod in self.modules.items()
        ]
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - cleanup."""
        self.disconnect_all()
    
    def __repr__(self):
        return (
            f"Bioreactor('{self.experiment_name}', "
            f"modules={len(self.modules)})"
        )
