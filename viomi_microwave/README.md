# Viomi Microwave

Autonomous Home Assistant integration for `viomi.microwave.v1`.

This integration does **not** require Xiaomi Home. It uses `python-miio` only
for local MiIO transport. Home Assistant's `DataUpdateCoordinator` is the
single source of truth for cached state and availability, while the MIoT
transport layer only performs device I/O and normalizes MIoT responses.

The polling and entity lifecycle follow Home Assistant coordinator patterns
and the useful local-MIoT semantics used by `hass-xiaomi-miot`: successful
property reads update only successful values, successful writes are reflected
immediately and then reconciled with the device, and device I/O is serialized.

The MIoT-Spec entity mapping is kept separate from transport/state logic.

## Installation

Copy the `viomi_microwave` folder into `config/custom_components/` (or install
via HACS if published).

## Configuration

Settings → Devices & services → Add Integration → **Viomi Microwave**

Provide the device IP address and the 32-character token.

## Supported entities

| Platform | Entities |
|----------|----------|
| Sensor   | Status, Time left, Fault, Door state, Turn reminder |
| Select   | Cook mode, Heat level, Menu order |
| Number   | Target time, Cooking weight, Target cooking measure |
| Switch   | Physical controls locked |
| Button   | Start cook, Cancel cooking, Pause, Resume cook |
| Event    | Cooking finished |

## Requirements

- Home Assistant 2026.12+
- `python-miio==0.5.12`
