# CodeHair rules

Generated from `codehair/rules.py` by `python -m codehair rules --markdown`. Do not edit by hand:
`tests/test_tier0.py` fails when this file and the catalogue disagree.

Severity is what a finding costs: **blocker** stops a release, **major** needs an answer,
**minor** is worth fixing, **info** is for the record. Evidence is how it was established:
**MEASURED** (bytes read), **READ** (a file's stated contents), **INFERRED**, **ASSUMED**.

| Rule | Severity | Evidence | Tier | Finding | Goes red when |
|---|---|---|---|---|---|
| `CH-BL-001` | major | MEASURED | 0 | File in the baseline is missing from this package | a --baseline manifest lists a file this package does not contain, so players who installed the previous release keep a file the new one dropped |
| `CH-BL-002` | major | MEASURED | 0 | Record in the baseline is missing from this plugin | a baseline manifest fingerprints this plugin and a record it listed is absent now. Not reported when the record reappears with the same low 24 FormID bits and type: that is a master addition renumbering the plugin, not a deletion (an edited one is a change). The pairing is per record, so a release that renumbers and also deletes reports only the deletion |
| `CH-CLM-001` | major | MEASURED | 0 | Version claim differs from the expected version | fomod/Info.xml carries a <Version> and --expect-version names a different one. Never pre-existing: the expected version is a run argument, so a release bump that skips the file is a new finding even when the file is byte-identical |
| `CH-CLM-002` | minor | READ | 0 | Expected version but the package claims none | --expect-version is given and no fomod <Version> element exists to compare it with |
| `CH-NIF-001` | major | READ | 0 | VR-breaking skeleton node name in a mesh | a .nif contains the ASCII name PreWEAPON or PreSHIELD; on VR the skeleton validator fails on these nodes. Severity is major when --target vr, info otherwise |
| `CH-NIF-002` | major | MEASURED | 0 | File does not start with a NIF header | a .nif does not begin with 'NetImmerse File Format' or 'Gamebryo File Format' |
| `CH-PKG-001` | blocker | MEASURED | 0 | Unsafe path in package | an entry is absolute, uses a backslash separator, or contains a `..` segment |
| `CH-PKG-002` | major | MEASURED | 0 | Path collides ignoring case | two entries differ only by letter case, so one silently replaces the other on Windows |
| `CH-PKG-003` | blocker | MEASURED | 0 | Native source or a nested archive shipped | in the release profile: a .sln/.vcxproj/.cpp/.h/.c sits inside the package outside Scripts/Source, or any profile: a .zip does. profile=installed records the source tree as a note, because there it is its own mod folder |
| `CH-PKG-004` | minor | MEASURED | 0 | Junk or editor-backup file | an OS metadata file (.DS_Store, Thumbs.db, desktop.ini) or an editor/backup suffix (.log, .bak, .tmp, .old, .orig, .psd, .lnk, .url, .swp) is in the package |
| `CH-PKG-005` | blocker | MEASURED | 0 | FOMOD source not in the package | a <file source="..."> in <root>/fomod/ModuleConfig.xml resolves to no entry, so the installer copies nothing for that option. A ModuleConfig anywhere else in the tree is a build input: it is not checked, and a could-not-check note says so |
| `CH-PKG-006` | blocker | MEASURED | 0 | FOMOD destination escapes Data | an <install destination="..."> holds `..` or is absolute, so the installer can write outside the game's Data folder |
| `CH-PKG-007` | blocker | MEASURED | 0 | Package holds no files | the package (folder or zip) contains zero file entries |
| `CH-PKG-008` | blocker | MEASURED | 0 | FOMOD XML does not parse | ModuleConfig.xml or Info.xml is not well-formed XML, so no mod manager can read it |
| `CH-PKG-009` | minor | MEASURED | 0 | No readme or no license at the package root | in the release profile only: no entry at the package root is named readme* and none is named license*/licence*/copying*. profile=installed records a note instead, because an install keeps those on the mod page |
| `CH-PKG-011` | blocker | MEASURED | 0 | Private plugin inside the package | a file named in the config's `private_plugins` list is inside the package, at any depth |
| `CH-PKG-012` | minor | MEASURED | 0 | Build artefact shipped | a .pdb/.obj/.lib/.ilk/.exp/.pch/.ncb/.suo/.idb sits inside the package. Harmless in game but bloat, and a .pdb leaks symbols |
| `CH-PLG-001` | blocker | MEASURED | 0 | Plugin cannot be parsed | the TES4 header is missing, a record runs past its group, or a GRUP has an impossible size: the game would not load this file either |
| `CH-PLG-002` | major | MEASURED | 0 | Master is neither official, shipped, nor declared | a plugin lists a master that is not official content (base game, SkyrimVR, or a Creation Club `cc*` file matched by `official_master_patterns`), is not inside the package, and is not in the config's `declared_masters`. With `installed_masters_root` set and the master present in another installed package, the finding is info instead of major |
| `CH-PLG-003` | major | MEASURED | 0 | Light plugin record cannot fit in 12 bits | an ESL-flagged plugin defines a record whose FormID uses bits 12-23: the runtime encodes a light plugin's object id in 12 bits, so the id cannot be represented |
| `CH-PLG-004` | major | MEASURED | 0 | Plugin parsed only partly | the parser reports a compressed record that does not inflate, a duplicate FormID, a dangling XXXX, or a master index past the master list |
| `CH-PLG-005` | info | MEASURED | 0 | Light plugin object id below 0x800 | an ESL-flagged plugin defines records with object ids below 0x800. Legal in the 12-bit space -- measured on shipped ESLs (0x1c, 0x27, 0x2f9) -- but the Creation Kit allocates from 0x800, so it is non-standard rather than broken |
| `CH-SCR-001` | major | READ | 0 | Script source with no compiled script | a .psc under Scripts/Source/ (the mod's own script) has no matching loose .pex and the package ships no BSA/BA2 that could hold it -> major. The same for a .psc anywhere else is minor: a source dump legitimately holds vanilla sources and CK leftovers. With an archive present, a could-not-check note instead |
| `CH-SCR-002` | info | READ | 0 | Compiled script without its source | a .pex has no matching .psc, so nobody can review or recompile it |
| `CH-SCR-003` | major | MEASURED | 0 | Not a Papyrus compiled script | a .pex does not start with the Papyrus magic (raw or zlib-compressed), so the engine rejects it |
| `CH-SCR-004` | info | INFERRED | 0 | Compiled script not compared with its source | always, when a .pex is present and no decompiler is wired in: the shipped bytes are unproven against the source they claim to be |
