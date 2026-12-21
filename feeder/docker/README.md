# NAS Dashboard feeder in Docker (Unraid)

This runs the existing `nasdash.py` feeder as a long-lived Docker container instead of installing Python and adding a boot job to Unraid.

## What it reads

The container uses host PID and network namespaces to read host CPU/memory/network information, and mounts Unraid's `disks.ini` and version file read-only. It includes `lm-sensors` for temperature discovery and `iproute2` for default-route/IP detection. The display's USB serial adapter is passed through as a container device.

## Deploy with Docker Compose

1. Clone/download this repository on Unraid, or copy the `feeder` directory to a location where you can build the image.
2. Ensure the screen's USB-UART adapter is connected. Find its device on Unraid with `ls -l /dev/serial/by-id/` or `ls -l /dev/ttyUSB*` / `ls -l /dev/ttyACM*`.
3. From the `feeder` directory, build and start:

   ```bash
   SERIAL_DEVICE=/dev/ttyUSB0 docker compose up -d --build
   ```

   Replace `/dev/ttyUSB0` with the actual host device (for example `/dev/ttyACM0`).

4. The device is mapped inside the container to `/dev/ttyUSB0`; the compose command sets the feeder's serial port accordingly. If you change the container device target, update `SERIAL_PORT` too.
5. The config is stored persistently at `/mnt/user/appdata/nas-dashboard/config.json`. If it doesn't exist, the feeder auto-detects sources and uses defaults. You can create it from `feeder/config.example.json` if you want to customize settings.
6. Check startup and serial connection:

   ```bash
   docker logs -f nas-dashboard
   ```

## Unraid Docker UI

You can also build the image from the Dockerfile and add a container in Unraid's Docker tab. Configure:

- **Network type:** Host
- **PID:** Host (if the template exposes this option)
- **Privileged:** On (needed for broad hardware sensor access on some systems)
- **Device:** host USB serial device mapped to `/dev/ttyUSB0`
- **Path:** appdata directory mapped to `/config`
- **Read-only paths:** `/sys`, `/var/local/emhttp/disks.ini`, and `/etc/unraid-version`
- **Command:** `--config /config/config.json --port /dev/ttyUSB0`

## Manage it

- Logs: `docker logs -f nas-dashboard`
- Restart: `docker restart nas-dashboard`
- Stop: `docker stop nas-dashboard`
- Update/rebuild after feeder changes: `docker compose up -d --build`

## Notes / limitations

- This is an initial Unraid-oriented container setup; verify the sensor and serial device paths on your host.
- `privileged: true` grants broad host-device access. It is convenient for testing hardware sensors but is more permissive than ideal. Once the exact sensors and device requirements are confirmed, the container can be tightened.
- Docker's host PID namespace is used for host process/system visibility. The script primarily reads `/proc`, `/sys`, and Unraid's disk metadata.
- Whole-system UPS watts still require apcupsd/NIS access as configured in `config.json`.
- The dashboard feeder is the only service in this Compose stack; no network ports are exposed.
