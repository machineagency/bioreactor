import espcamera
import busio
import microcontroller


# XIAO ESP32S3 Sense — OV2640 pin assignments (from Seeed schematic)
_P = microcontroller.pin
_CAM_DATA  = [_P.GPIO15, _P.GPIO17, _P.GPIO18, _P.GPIO16,
              _P.GPIO14, _P.GPIO12, _P.GPIO11, _P.GPIO48]
_CAM_XCLK  = _P.GPIO10
_CAM_PCLK  = _P.GPIO13
_CAM_VSYNC = _P.GPIO38
_CAM_HREF  = _P.GPIO47
_CAM_SIOC  = _P.GPIO39   # SCCB SCL
_CAM_SIOD  = _P.GPIO40   # SCCB SDA


def register(hw):
    """Initialize and register OV2640 camera (XIAO ESP32S3 Sense).

    The camera is registered as a sensor so it appears in get_capabilities.
    The actual capture logic lives in the 'capture_image' command in code.py.
    """
    try:
        camera_i2c = busio.I2C(_CAM_SIOC, _CAM_SIOD)

        cam = espcamera.Camera(
            data_pins=_CAM_DATA,
            external_clock_pin=_CAM_XCLK,
            pixel_clock_pin=_CAM_PCLK,
            vsync_pin=_CAM_VSYNC,
            href_pin=_CAM_HREF,
            pixel_format=espcamera.PixelFormat.JPEG,
            frame_size=espcamera.FrameSize.QQVGA,  # 160x120 default
            i2c=camera_i2c,
            external_clock_frequency=20_000_000,
            framebuffer_count=1,
        )

        hw.register_sensor('camera', cam, {
            'type': 'camera',
            'model': 'OV2640',
            'interface': 'parallel',
            'pixel_format': 'jpeg',
            'default_resolution': 'QQVGA',
            'supported_resolutions': ['QQVGA', 'QVGA', 'SVGA'],
        })
    except Exception as e:
        print(f"✗ Camera init failed: {e}")
