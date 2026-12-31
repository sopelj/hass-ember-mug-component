# Changelog

## [1.6.0]

## Added
- Detect Ember Mug 3 (Thanks [@kfiducia](https://github.com/kfiducia))

## Fixed
- Abort on stale devices and use nearest device (Thanks [@kfiducia](https://github.com/kfiducia))
- Setup no longer crashes if pairing times out or the Bluetooth proxy cannot pair (Thanks [@kfiducia](https://github.com/kfiducia))

### Changes
- Update to python-ember-mug==1.6.0b

## [1.5.4]

## Added
- Arabic translations (Thanks [@A-AL-ANAZI](https://github.com/A-AL-ANAZI))
- European Portuguese translations (Thanks [@GuilhermePintao](https://github.com/GuilhermePintao))
- German translations (Thanks [@KindOfNerdy](https://github.com/KindOfNerdy))
- Link to another Ember Mug Card in README (Thanks [@KindOfNerdy](https://github.com/KindOfNerdy))

### Fixes
- Use retry_connector in setup flow to avoid issues settings up

### Maintenance
- Update dependencies

## [1.5.3]

### Fixes
- Raise error as before if all attributes fail to update [#174](https://github.com/sopelj/hass-ember-mug-component/issues/174)
- Fix initialisation of persistent_data [#175](https://github.com/sopelj/hass-ember-mug-component/issues/175)

## [1.5.2]

### Fixes
- Fix incorrect key name for `switch.turn_on` for temperature [#172](https://github.com/sopelj/hass-ember-mug-component/issues/172)

## [1.5.1]

### Changes
- Update to python-ember-mug==1.5.0

### Added
- Local brand assets (Thanks [@frenck](https://github.com/frenck!)
- Add integration category for the new Marketplace

### Fixes
- Async startup job (Thanks [@GizmoGoody](https://github.com/GizmoGoody)!)
- Make update not fail if name attribute is missing attribute[#142](https://github.com/sopelj/hass-ember-mug-component/issues/142)

## [1.5.0]

### Fixes
- [Use version 1.4.0 of python-ember-mug to fix bleak deps #131](https://github.com/sopelj/hass-ember-mug-component/issues/131)
- [Add timeout to disconnect callback to fix blocking shutdown #126](https://github.com/sopelj/hass-ember-mug-component/issues/126)

### Notes
* Requires Home Assistant 2026.6+ (`bleak` version incompatibilities)
* Will add more changes to minor version, but I didn't want to delay

## [1.4.1]

### Changes
- [Add check for testing SIG for Copper Mug](https://github.com/sopelj/hass-ember-mug-component/issues/101)
- [Add 0x82 for White Mug](https://github.com/sopelj/hass-ember-mug-component/issues/101)

## [1.4.0]

### Changes
- Internal changes for temperature handling

### Fixes
- [Fix manufacture data detection for 14oz Stainless Steel and Copper Mugs](https://github.com/sopelj/hass-ember-mug-component/issues/101)
- [Move startup to background task to speedup startup time](https://github.com/sopelj/hass-ember-mug-component/pull/107)(Thanks [@jianyu-li](https://github.com/jianyu-li))
- Fix rounding/conversion errors with Fahrenheit [#97](https://github.com/sopelj/hass-ember-mug-component/issues/97) & [#106](https://github.com/sopelj/hass-ember-mug-component/issues/106)

### Notes
* Requires Home Assistant 2025.8+ (`bleak` version incompatibilities)

## [1.3.0]

### Fixes
- Prevent error with persistent data [#67](https://github.com/sopelj/hass-ember-mug-component/issues/67)
- Update config flow for 2024.11
- [Fix manufacture data detection for 14oz model](https://github.com/sopelj/python-ember-mug/pull/68) (thanks [@Flight-Lab](https://github.com/Flight-Lab))
- Bump python-ember-mug to 1.2.0 to remove tests folder

### Notes
* Requires Home Assistant 2024.11+ ([config flow change](https://developers.home-assistant.io/blog/2024/11/12/options-flow/))

## [1.2.1]

### Fixes
- Prevent error on startup caused Model info not being available

## [1.2.0]

### Added
* Model ID in DeviceInfo (added in 2024.8)

### Changes
* Use new async_setup method (added in 2024.8)
* Don't trigger update, if data is unchanged.
* Bumped library versions for HASS 2024.8

### Notes
* Requires Home Assistant 2024.8+

## [1.1.0]

### Changes
* Upgrade to python-ember-mug 1.0.1
* Move data to `entry.runtime_data` introduced in Home Assistant 2024.4

### Notes
* Requires Home Assistant 2024.4+ and Python 3.12

## [1.0.0]

# Added
* Pre-defined presets to set your temperature [#45](https://github.com/sopelj/hass-ember-mug-component/issues/45)

# Fix
* Make data serializable for compatibility with MQTT Stream component [#47](https://github.com/sopelj/hass-ember-mug-component/issues/47)

## [0.9.0]

### Added
* Support for Tumbler
* Model information, capacity, colour and number.

### Changes
* Device discovery method changed (internally)
* "Unknown" state for newer models renamed to "Standby"
* Mug references changed to be device-agnostic as much as possible

### Notes
* Requires Home Assistant 2023.9+

## [0.8.0]

### Added
* Support for Python 3.12 for Home Assistant 2023.11+
* Name and document support of Travel Mug 2 (Thanks @z-master42!)

### Changes
* Updated minimal requirements to match latest Home Assistant

### Removed
* Removed support for Python 3.10 as Home Assistant no longer supports it.

### Notes
* Requires Home Assistant 2023.8+

## [0.7.1]

### Fixed
* Attribute name error in Colour in light entity causing setup errors

## [0.7.0]

### Added
* Added support for Travel Mug (Thanks @bmcclure)!
  * Added Volume Level attribute for Travel Mug
* Added services/characteristic logging if debugging (only useful for devs)

### Changes
* Entity ID prefix is changed for non "Mug" entities.
  * It is now: `ember_cup` for the Cup
  * And: `ember_travel_mug` for the Travel Mug.

## [0.6.1]

### Added
* Debug option in config (for development)
* Add support for Ember Cup
* Allow Travel Mug to be setup although, they are not supported yet.

## [0.6.0]

### Notes
* Requires Home Assistant 2023.4+

### Features
* Use new translations for entity names and state attributes

### Fixes
* Pairing with Bluetooth Proxies (just because of Home Assistant 2023.4)


## [0.5.2]

### Changes
* Request only connectable adapters

## [0.5.1]

### Notes
* Requires Home Assistant 2023.3+

### Fixed
* Compatibility with changes decimal precision option


## [0.5.0]

### Notes
* Requires Home Assistant 2023.2+
* Only supports Python 3.10+ (like 2023.2)

### Added
* Binary sensor for low battery warning
* Light Entity for Mug LED
* Text Entity for Mug Name
* Select Entity for Mug Temperature Unit
* Translations (en/fr) for entity states/attributes
* *Partial* support for Bluetooth Proxies

### Changed
* Target Temperature sensor was converted to editable Number Entity
* Entity IDs were renamed to follow standard format and facilitate multiple mugs `{domain}.ember_mug_{mac_address}_{name}`

### Removed
* Removed custom services. Replaced with built-in calls to new entities:
  * Mug Name: `text.set_value`
  * Temperature Unit: `select.select_option`
  * Target Temp: `number.set_value`
  * Mug LED: `light.turn_on` (Only changes RGB value. Turn Off and brightness do nothing.)

## [0.4.1]

### Added
* Add binary sensor for if the mug is on its base (Thanks @bwduncan!)

### Fixed
* Set unavailable on error (Thanks @winstona!)
* Don't try to pair on Bluetooth Proxies. (Doesn't fix proxies, but doesn't crash)

## [0.4.0]

### Added
* Support for the new Bluetooth Integration in Home Assistant 2022.8
* Automatic discovery of device

### Changed
* Changed to new Bluetooth Integration, so old device needs to be removed and re-added after update.

## [0.3.1]

### Fixed
*  Fix error decoding dsk for some people

## [0.3.0]

### Notes
* Only works on Home Assistant 2022.8 with Bluetooth Integration Disabled

### Fixed
* Fixes to make it run on Home Assistant 2022.8.X as long as the Bluetooth Integration is disabled

## [0.2.3]

### Fixed
* Bump bleak version

## [0.2.2]

### Fixed
* Add stack trace for debugging and test a few fixes
* Try top improve logging and update manifest with issues link

## [0.2.1]

### Added
* Config Flow: The integration can (and should) now be set up via the UI using config flow.

### Fixed
* Add stack trace for debugging and test a few fixes
* Try top improve logging and update manifest with issues link

## [0.1.2]

### Changed
* Update bleak to 0.13.0
* Update readme slightly

## [0.1.1]

### Changed
* Upgrade Bleak to 0.12.1

## [0.1.0]

### Added
* Initial Release

### Changed
* feat: Update doc, version number and add a license on principle.
