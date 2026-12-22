# Viomi Microwave for Home Assistant

A local Home Assistant custom integration for the Viomi VBMO01 microwave (`viomi.microwave.v1`). It connects directly to the microwave over the local MiIO protocol and does not require Xiaomi Home or Xiaomi Cloud.

[![Open Viomi Microwave in Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=gfrantsau&repository=viomi-microwave-local&category=integration)

## Installation

### Home Assistant 2026.11+

Home Assistant includes the Marketplace interface backed by HACS. Use the button above to open this repository in the Marketplace. When the repository is not yet in the public catalog, Home Assistant will offer to add it as a custom repository, after which it can be installed and updated from the Marketplace.

### Manual HACS custom repository

In Marketplace, open the repository/custom repository flow and add:

`https://github.com/gfrantsau/viomi-microwave-local`

Select **Integration** and install **Viomi Microwave**.

### Manual installation

Copy `custom_components/viomi_microwave` to the `custom_components` directory of your Home Assistant configuration and restart Home Assistant.

## Setup

Go to **Settings → Devices & services → Add Integration → Viomi Microwave** and enter:

- the microwave IP address;
- the 32-character MiIO device token.

The integration verifies that the device model is `viomi.microwave.v1` before creating the config entry.

## Supported entities

| Platform | Entities |
| --- | --- |
| Sensor | Status, Time left, Fault, Door state, Turn reminder |
| Select | Cook mode, Heat level, Menu order |
| Number | Target time, Cooking weight, Target cooking measure |
| Switch | Physical controls locked |
| Button | Start cook, Cancel cooking, Pause, Resume cook |
| Event | Cooking finished |

## Requirements

- Home Assistant 2026.12 or newer
- `python-miio==0.5.12`
- Local network access to the microwave

## Notes

The integration is intentionally autonomous from Xiaomi Home. Device communication, polling, entity state, and actions are handled locally by the integration.

This is a custom Home Assistant integration and is not part of Home Assistant Core.

## License

MIT. See [LICENSE](LICENSE).
