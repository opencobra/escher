# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]
### Added
- `Builder.save_html(filepath, js_source='local')` embeds the Escher JavaScript bundled with the Python package instead of loading it from unpkg, so the saved page matches the installed version and works offline. By default (`js_source='cdn'`) the page still loads `escher.min.js` from unpkg for the version in `package.json`, which runs the published npm code even when the installed package is newer.

### Changed
- The JavaScript is built with Vite instead of webpack and Babel. `dist/escher.js`, `dist/escher.min.js` and the `escher` global are unchanged, and CSS is still injected by the script. The output targets ES2015, which the webpack bundle already required through its dependencies.
- Building from source requires Node.js 18 or later.

### Fixed
- `py/escher/static/escher.min.js` (and its `package.json`) had not been regenerated since 2025-10-27. CI now checks that everything in `py/escher/static` matches a fresh `npm run build && npm run copy`.

## [1.8.2] - 2025-10-27
### Changed
- Updated the `sbml2escher.py` script to use the latest version of the documentation.

## [1.8.1] - 2024-10-25
### Changed
- Re-tagged the repository to ensure that the Read the Docs `stable` version points to the latest release.

## [1.8.0] - 2024-10-24
### Added
- Added support for Python 3.12.
- Added the `sbml2escher.py` script, which supports converting SBML or CellDesigner-format SBML data to Escher JSON format.
- Added animation support for reaction data.
- Added the "Import Background", "Clear Background", and "Export as GIF" options to the map menu.
- Added the following features to the settings menu: "Open in VMH/biGG", "Line Style", "Hide No Data Reactions", and "Animation Speed".
- Added initial API support for `show_reaction_data_animation`, `animation_line_style`, `reaction_data_threshold`, `hidden_no_data_reaction`, `open_in_vmh`, `vmh_basic_url`, and `background_image_url`.

### Changed
- Migrated the test framework from Mochapack to Vitest.

### Fixed
- Fixed several bugs and optimized the logic for initializing and adding elements.
