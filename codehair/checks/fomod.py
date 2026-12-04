"""One owner for "which XML file is the package's installer".

Four checks used to answer this question independently, and one of them (`_version_claims` in
content.py) answered it differently: it accepted an `Info.xml` anywhere in the tree. A package with
`fomod/Info.xml` = 1.0.0 and `source/Mod/installer/fomod/Info.xml` = 0.1 then produced a false
version mismatch -- the same class the FOMOD checks were fixed for.

The rule: the installer lives at `<root>/fomod/`. Anything deeper is a build input, is not checked,
and `nested_configs` exists so a check can say so out loud.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET

ROOT = "fomod/"

MODULE_CONFIG = ROOT + "moduleconfig.xml"
INFO = ROOT + "info.xml"


def installer(ctx, name):
    """The installer XML called `name` at <root>/fomod/, or None."""
    for entry in ctx.entries():
        if entry.path.lower() == name:
            return entry
    return None


def parse(ctx, entry):
    """(ElementTree root, error string) for one XML entry, cached by path."""
    def build():
        try:
            return ET.fromstring(ctx.package.read(entry.path)), None
        except ET.ParseError as exc:
            return None, str(exc)

    return ctx.cache("xml:" + entry.path.lower(), build)


def nested_configs(ctx):
    """ModuleConfig.xml files that are NOT the installer: deliberately unchecked, never silent."""
    def build():
        return [e for e in ctx.entries()
                if e.path.lower().endswith("moduleconfig.xml") and e.path.lower() != MODULE_CONFIG]

    return ctx.cache("nested-fomod", build)
