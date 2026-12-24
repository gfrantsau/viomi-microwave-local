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

## Supported cooking controls

The integration mirrors the device's MIoT controls and applies the tighter ranges exposed by the official cooking UI.

| Mode | Controls |
| --- | --- |
| Quick Start | Default mode; selecting it invokes Cancel cooking; High power fixed; Start, Pause, Stop, Target time (only while running or paused), Extend cooking (+30 s while running) |
| Microwave | Power: 5 levels; time: 10–3600 s, 1 s step |
| Defrost by weight | Weight: 100–1500 g, 100 g step |
| Defrost by time | Time: 10–3600 s, 1 s step |
| Roast | Time: 10–3600 s, 1 s step |
| Combo 1 | Time: 10–3600 s, 1 s step |
| Combo 2 | Time: 10–3600 s, 1 s step |

### Auto programs

| Recipe | Allowed value(s) |
| --- | --- |
| Potato | 250 g, 500 g, 750 g |
| Pasta | 50 g, 100 g, 150 g |
| Pizza | 200 g, 400 g |
| Popcorn | 100 g |
| Vegetable | 200 g, 400 g, 600 g |
| Beverage | 1 cup, 2 cups, 3 cups |
| Meat | 200 g, 400 g, 600 g |
| Fish | 200 g, 400 g, 600 g |

The former **Dough** program is exposed as **Pasta**, while keeping the device's MIoT menu-order value unchanged.

## Supported entities

| Platform | Entities |
| --- | --- |
| Sensor | Status, Time left, Fault, Door state, Turn reminder |
| Select | Cook mode, Power level, Recipe |
| Number | Target time, Cooking weight, Beverage quantity |
| Switch | Physical controls locked |
| Button | Start cook, Cancel cooking, Pause, Resume cook, Extend cooking |
| Event | Cooking finished |

The controls are mode-aware: Quick Start is the default mode, its power is fixed at High, Cancel cooking switches the selected mode back to Quick Start, Target time is available only after Start or while paused, and Extend cooking adds 30 seconds to the running Quick Start timer without stopping the countdown. Other incompatible controls are hidden, recipe weight limits follow the selected auto program, and beverage quantity is limited to 1–3 cups.

## Requirements

- Home Assistant 2026.12 or newer
- `python-miio>=0.5.12`
- Local network access to the microwave

## Notes

The integration is intentionally autonomous from Xiaomi Home. Device communication, polling, entity state, and actions are handled locally by the integration.

This is a custom Home Assistant integration and is not part of Home Assistant Core.

## License

MIT. See [LICENSE](LICENSE).
