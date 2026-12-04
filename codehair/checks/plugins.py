"""Plugin rules: does the file load, and does it depend on something the player has?"""
from __future__ import annotations

import os
from fnmatch import fnmatch
from functools import lru_cache

from .. import esp
from ..model import Finding
from . import rule

PLUGIN_EXT = esp.PLUGIN_EXT


def _plugins(ctx):
    """[(entry, Plugin|None, error|None)] for every plugin entry, parsed once."""

    def build():
        out = []
        for e in ctx.entries():
            if os.path.splitext(e.path.lower())[1] not in PLUGIN_EXT:
                continue
            try:
                out.append((e, esp.parse(ctx.package.read(e.path)), None))
            except esp.PluginError as exc:
                out.append((e, None, str(exc)))
        return out

    return ctx.cache("plugins", build)


@rule("CH-PLG-001")
def plugins_parse(ctx):
    out = []
    for entry, plugin, error in _plugins(ctx):
        if error:
            out.append(Finding("CH-PLG-001", "blocker",
                               "Plugin cannot be parsed: {}".format(entry.path), error,
                               entry.path, "MEASURED"))
    return out


def _installed_masters(ctx):
    """Base names of every plugin under the configured mods folder, walked once per root."""

    def build():
        root = ctx.cfg.get("installed_masters_root")
        if not root or not os.path.isdir(root):
            return frozenset()
        return _plugin_names_under(os.path.abspath(root))

    return ctx.cache("installed-masters", build)


@lru_cache(maxsize=4)
def _plugin_names_under(root):
    found = set()
    for base, dirs, files in os.walk(root):
        for name in files:
            if os.path.splitext(name.lower())[1] in PLUGIN_EXT:
                found.add(name.lower())
    return frozenset(found)


def _is_official(master, cfg):
    low = master.lower()
    if low in set(cfg.get("known_masters") or []):
        return True
    return any(fnmatch(low, pattern) for pattern in (cfg.get("official_master_patterns") or []))


@rule("CH-PLG-002")
def masters_available(ctx):
    declared = set(ctx.cfg.get("declared_masters") or [])
    shipped = ctx.package.basenames_lower
    out = []
    for entry, plugin, error in _plugins(ctx):
        if error:
            continue
        installed = _installed_masters(ctx)
        for master in plugin.masters:
            low = master.lower()
            if _is_official(master, ctx.cfg) or low in shipped or low in declared:
                continue
            if low in installed:
                out.append(Finding("CH-PLG-002", "info",
                                   "Master provided by another installed mod: {}".format(master),
                                   "{} does not ship it. On this machine it is installed; a player "
                                   "only has it if the mod page states it as a requirement.".format(
                                       entry.path), entry.path, "MEASURED"))
                continue
            out.append(Finding("CH-PLG-002", "major",
                               "Master neither vanilla, shipped, nor declared: {}".format(master),
                               "{} needs it. On a fresh install the plugin fails to load; on the "
                               "author's install it works, which is why in-game testing cannot "
                               "catch this class.".format(entry.path),
                               entry.path, "MEASURED"))
    return out


@rule("CH-PLG-003")
def light_plugin_formids(ctx):
    """A light plugin's object id is 12 bits at runtime. Bits 12-23 set is unrepresentable.

    Aggregated per plugin: one ESL had 2,409 records, and 2,409 identical findings bury the one
    that matters.
    """
    out = []
    for entry, plugin, error in _plugins(ctx):
        if error or not plugin.is_light:
            continue
        wide = [r for r in plugin.new_records() if r.formid & 0x00FFF000]
        if wide:
            out.append(Finding("CH-PLG-003", "major",
                               "{} light-plugin record(s) do not fit in 12 bits".format(len(wide)),
                               "First: {} {:08X} {}. The runtime encodes a light plugin's object id "
                               "in 12 bits, so these ids cannot be represented.".format(
                                   wide[0].type, wide[0].formid, wide[0].edid or "(no EDID)"),
                               entry.path, "MEASURED",
                               records=tuple(esp.record_key(r) for r in wide)))
    return out


@rule("CH-PLG-005")
def light_plugin_low_ids(ctx):
    """Object ids below 0x800 are legal (measured on shipped ESLs) but non-standard."""
    out = []
    for entry, plugin, error in _plugins(ctx):
        if error or not plugin.is_light:
            continue
        low = [r for r in plugin.new_records()
               if not (r.formid & 0x00FFF000) and (r.formid & 0xFFF) < 0x800]
        if low:
            smallest = min(r.formid for r in low)
            out.append(Finding("CH-PLG-005", "info",
                               "{} light-plugin record(s) use object ids below 0x800".format(len(low)),
                               "Smallest: {:08X}. Legal in the 12-bit space, but the Creation Kit "
                               "allocates from 0x800, so a tool that assumes that floor may "
                               "mishandle these.".format(smallest),
                               entry.path, "MEASURED",
                               records=tuple(esp.record_key(r) for r in low)))
    return out


@rule("CH-PLG-004")
def plugin_problems(ctx):
    out = []
    for entry, plugin, error in _plugins(ctx):
        if error or not plugin.problems:
            continue
        detail = "\n".join(plugin.problems[:8])
        if len(plugin.problems) > 8:
            detail += "\n(+{} more)".format(len(plugin.problems) - 8)
        out.append(Finding("CH-PLG-004", "major",
                           "Plugin parsed only partly: {} problem(s)".format(len(plugin.problems)),
                           detail, entry.path, "MEASURED"))
    return out
