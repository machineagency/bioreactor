import board
import pwmio
from adafruit_motor import motor


def register(hw):
    """Initialize and register DC motors for pumps/bubblers."""
    # Pin mapping: D9=GPIO8, D2=GPIO3, D3=GPIO4, D1=GPIO2, D0=GPIO1
    # NOTE: GPIO9 has no D-pin on XIAO ESP32S3 — motor_1A may need rewiring
    motor_configs = [
        ('motor_1A', board.D9, board.D10, 'pump'),
        ('motor_2A', board.D2, board.D3, 'pump'),
        ('motor_2B', board.D1, board.D0, 'bubbler')
    ]

    for name, pin1, pin2, function in motor_configs:
        try:
            pwm1 = pwmio.PWMOut(pin1, frequency=25)
            pwm2 = pwmio.PWMOut(pin2, frequency=25)
            dc_motor = motor.DCMotor(pwm1, pwm2)
            dc_motor.decay_mode = motor.SLOW_DECAY
            dc_motor.throttle = 0  # Start stopped

            hw.register_actuator(name, dc_motor, {
                'type': 'dc_motor',
                'function': function,
                'throttle_range': [-100, 100],
                'pins': [str(pin1), str(pin2)]
            })
        except Exception as e:
            print(f"✗ {name} init failed: {e}")
