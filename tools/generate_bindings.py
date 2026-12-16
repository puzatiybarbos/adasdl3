#!/usr/bin/env python3
"""Generate the AdaSdl3 thin binding from the SDL3 C headers.

The generator uses clang's JSON AST dump plus clang's macro dump and record
layout dump.  It writes the Ada specification files under ../src.  Manual
bodies (for header-only inline helpers and variadic wrappers) live in
../src/manual and are not overwritten by this script.

Usage:
    python3 AdaSdl3/tools/generate_bindings.py [--sdl-root PATH]
"""

from __future__ import annotations

import argparse
import collections
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_ROOT = HERE.parents[1]
DEFAULT_OUT = HERE.parent / "src"

RESERVED = set(
    """abort abs abstract accept access aliased all and array at begin body case
    constant declare delay delta digits do else elsif end entry exception exit
    for function generic goto if in interface is limited loop mod new not null
    of or others out overriding package pragma private procedure protected raise
    range record rem renames requeue return reverse select separate some subtype
    synchronized tagged task terminate then type until use when while with
    xor true false""".split()
)

EXCLUDED_HEADERS = {
    "SDL_begin_code.h",
    "SDL_close_code.h",
    "SDL_dlopennote.h",
    "SDL_egl.h",
    "SDL_main_impl.h",
    "SDL_oldnames.h",
    "SDL_opengl.h",
    "SDL_opengl_glext.h",
    "SDL_opengles.h",
    "SDL_opengles2.h",
    "SDL_opengles2_gl2.h",
    "SDL_opengles2_gl2ext.h",
    "SDL_opengles2_gl2platform.h",
    "SDL_opengles2_khrplatform.h",
    "SDL_platform_defines.h",
    "SDL_revision.h",
}

HEADER_PKG = {
    "SDL_assert.h": "Assert",
    "SDL_asyncio.h": "Async_IO",
    "SDL_atomic.h": "Atomic",
    "SDL_audio.h": "Audio",
    "SDL_blendmode.h": "Blendmode",
    "SDL_bits.h": "Bits",
    "SDL_camera.h": "Camera",
    "SDL_clipboard.h": "Clipboard",
    "SDL_cpuinfo.h": "CPU_Info",
    "SDL_dialog.h": "Dialog",
    "SDL_endian.h": "Endian",
    "SDL_error.h": "Error",
    "SDL_events.h": "Events",
    "SDL_filesystem.h": "Filesystem",
    "SDL_gamepad.h": "Gamepad",
    "SDL_gpu.h": "GPU",
    "SDL_guid.h": "GUID",
    "SDL_haptic.h": "Haptic",
    "SDL_hidapi.h": "HIDAPI",
    "SDL_hints.h": "Hints",
    "SDL_init.h": "Init",
    "SDL_iostream.h": "IO_Stream",
    "SDL_joystick.h": "Joystick",
    "SDL_keyboard.h": "Keyboard",
    "SDL_keycode.h": "Keycode",
    "SDL_loadso.h": "Load_SO",
    "SDL_locale.h": "Locale",
    "SDL_log.h": "Log",
    "SDL_main.h": "Main",
    "SDL_messagebox.h": "Message_Box",
    "SDL_metal.h": "Metal",
    "SDL_misc.h": "Misc",
    "SDL_mouse.h": "Mouse",
    "SDL_mutex.h": "Mutex",
    "SDL_pen.h": "Pen",
    "SDL_pixels.h": "Pixels",
    "SDL_platform.h": "Platform",
    "SDL_power.h": "Power",
    "SDL_process.h": "Process",
    "SDL_properties.h": "Properties",
    "SDL_rect.h": "Rect",
    "SDL_render.h": "Render",
    "SDL_scancode.h": "Scancode",
    "SDL_sensor.h": "Sensor",
    "SDL_stdinc.h": "Stdinc",
    "SDL_storage.h": "Storage",
    "SDL_surface.h": "Surface",
    "SDL_system.h": "Platform",
    "SDL_thread.h": "Thread",
    "SDL_time.h": "Time",
    "SDL_timer.h": "Timer",
    "SDL_tray.h": "Tray",
    "SDL_touch.h": "Touch",
    "SDL_version.h": "Version",
    "SDL_video.h": "Video",
    "SDL_vulkan.h": "Vulkan",
}

PRIMITIVE_TYPEDEFS = {
    "Sint8",
    "Uint8",
    "Sint16",
    "Uint16",
    "Sint32",
    "Uint32",
    "Sint64",
    "Uint64",
}

PRIM_MAP = {
    "void": "Void",
    "bool": "Bool",
    "char": "C_Char",
    "signed char": "C_Signed_Char",
    "unsigned char": "C_Unsigned_Char",
    "short": "C_Short",
    "short int": "C_Short",
    "signed short": "C_Short",
    "signed short int": "C_Short",
    "unsigned short": "C_Unsigned_Short",
    "unsigned short int": "C_Unsigned_Short",
    "int": "C_Int",
    "signed": "C_Int",
    "signed int": "C_Int",
    "unsigned": "C_Unsigned",
    "unsigned int": "C_Unsigned",
    "long": "C_Long",
    "long int": "C_Long",
    "signed long": "C_Long",
    "unsigned long": "C_Unsigned_Long",
    "unsigned long int": "C_Unsigned_Long",
    "long long": "C_Long_Long",
    "long long int": "C_Long_Long",
    "signed long long": "C_Long_Long",
    "unsigned long long": "C_Unsigned_Long_Long",
    "unsigned long long int": "C_Unsigned_Long_Long",
    "float": "C_Float",
    "double": "C_Double",
    "long double": "C_Long_Double",
    "size_t": "C_Size_T",
    "ptrdiff_t": "C_Ptrdiff_T",
    "intptr_t": "C_Intptr_T",
    "uintptr_t": "C_Uintptr_T",
    "wchar_t": "C_Wchar_T",
    "Sint8": "Sint8",
    "Uint8": "Uint8",
    "Sint16": "Sint16",
    "Uint16": "Uint16",
    "Sint32": "Sint32",
    "Uint32": "Uint32",
    "Sint64": "Sint64",
    "Uint64": "Uint64",
    "int8_t": "Sint8",
    "uint8_t": "Uint8",
    "int16_t": "Sint16",
    "uint16_t": "Uint16",
    "int32_t": "Sint32",
    "uint32_t": "Uint32",
    "int64_t": "Sint64",
    "uint64_t": "Uint64",
}

# Public object-like macros are taken from these headers.  Internal-heavy
# headers (attributes, atomics, intrinsics, endian, platform defines, ...) are
# deliberately omitted.
MACRO_HEADERS = {
    "SDL_audio.h",
    "SDL_blendmode.h",
    "SDL_clipboard.h",
    "SDL_dialog.h",
    "SDL_error.h",
    "SDL_filesystem.h",
    "SDL_gamepad.h",
    "SDL_gpu.h",
    "SDL_haptic.h",
    "SDL_hidapi.h",
    "SDL_hints.h",
    "SDL_init.h",
    "SDL_iostream.h",
    "SDL_joystick.h",
    "SDL_keyboard.h",
    "SDL_keycode.h",
    "SDL_messagebox.h",
    "SDL_mouse.h",
    "SDL_pen.h",
    "SDL_pixels.h",
    "SDL_process.h",
    "SDL_properties.h",
    "SDL_render.h",
    "SDL_sensor.h",
    "SDL_stdinc.h",
    "SDL_surface.h",
    "SDL_thread.h",
    "SDL_timer.h",
    "SDL_touch.h",
    "SDL_tray.h",
    "SDL_version.h",
    "SDL_video.h",
}

# Names that look numeric but are implementation details, not API constants.
MACRO_NAME_DENY = {
    "SDL_malloc",
    "SDL_calloc",
    "SDL_realloc",
    "SDL_free",
    "SDL_memcpy",
    "SDL_memmove",
    "SDL_memset",
    "SDL_memcmp",
    "SDL_BeginThreadFunction",
    "SDL_EndThreadFunction",
    "SDL_ASSERT_LEVEL",
    "SDL_ASSERT_FILE",
    "SDL_SIZE_MAX",
    "SDL_FLT_EPSILON_",
    "SDL_NOLONGLONG",
}

# Additional declarations implemented in manual/*.adb bodies.  They are
# appended to the generated package specifications.
MANUAL_SPEC_EXTRAS: dict[str, str] = {}

MANUAL_SPEC_EXTRAS["Log"] = """
   --  String-based convenience wrappers around the variadic C logging API.
   procedure SDL_Log (Message : String);
   procedure SDL_LogTrace (Category : C_Int; Message : String);
   procedure SDL_LogVerbose (Category : C_Int; Message : String);
   procedure SDL_LogDebug (Category : C_Int; Message : String);
   procedure SDL_LogInfo (Category : C_Int; Message : String);
   procedure SDL_LogWarn (Category : C_Int; Message : String);
   procedure SDL_LogError (Category : C_Int; Message : String);
   procedure SDL_LogCritical (Category : C_Int; Message : String);
   procedure SDL_LogMessage
     (Category : C_Int; Priority : SDL_LogPriority; Message : String);
"""

MANUAL_SPEC_EXTRAS["Error"] = """
   --  Convenience wrapper around the variadic SDL_SetError().
   function SDL_SetError (Message : String) return Bool;
"""

MANUAL_SPEC_EXTRAS["Rect"] = """
   --  Header-only inline helpers from SDL_rect.h.
   procedure SDL_RectToFRect
     (rect : access constant SDL_Rect; frect : access SDL_FRect);
   function SDL_PointInRect
     (p : access constant SDL_Point; r : access constant SDL_Rect) return Bool;
   function SDL_RectEmpty (r : access constant SDL_Rect) return Bool;
   function SDL_RectsEqual
     (a : access constant SDL_Rect; b : access constant SDL_Rect) return Bool;
   function SDL_PointInRectFloat
     (p : access constant SDL_FPoint; r : access constant SDL_FRect) return Bool;
   function SDL_RectEmptyFloat (r : access constant SDL_FRect) return Bool;
   function SDL_RectsEqualEpsilon
     (a : access constant SDL_FRect; b : access constant SDL_FRect;
      epsilon : C_Float) return Bool;
   function SDL_RectsEqualFloat
     (a : access constant SDL_FRect; b : access constant SDL_FRect) return Bool;
"""

MANUAL_SPEC_EXTRAS["Bits"] = """
   --  Header-only inline helpers from SDL_bits.h.
   function SDL_MostSignificantBitIndex32 (x : Uint32) return C_Int;
   function SDL_HasExactlyOneBitSet32 (x : Uint32) return Bool;
"""

MANUAL_SPEC_EXTRAS["Endian"] = """
   --  Byte-swap helpers from SDL_endian.h (including header-only macros).
   function SDL_Swap16 (x : Uint16) return Uint16;
   function SDL_Swap32 (x : Uint32) return Uint32;
   function SDL_Swap64 (x : Uint64) return Uint64;
   function SDL_SwapFloat (x : C_Float) return C_Float;
   function SDL_Swap16LE (x : Uint16) return Uint16;
   function SDL_Swap16BE (x : Uint16) return Uint16;
   function SDL_Swap32LE (x : Uint32) return Uint32;
   function SDL_Swap32BE (x : Uint32) return Uint32;
   function SDL_Swap64LE (x : Uint64) return Uint64;
   function SDL_Swap64BE (x : Uint64) return Uint64;
   function SDL_SwapFloatLE (x : C_Float) return C_Float;
   function SDL_SwapFloatBE (x : C_Float) return C_Float;
"""

MANUAL_SPEC_EXTRAS["Thread"] = """
   --  Convenience wrappers for the SDL_CreateThread / WithProperties macros.
   function SDL_CreateThread
     (fn : SDL_ThreadFunction; name : C_String; data : Void_Pointer)
      return SDL_Thread_Access;
   function SDL_CreateThreadWithProperties
     (props : SDL_PropertiesID) return SDL_Thread_Access;
"""

MANUAL_SPEC_EXTRAS["Timer"] = """
   --  Time-unit conversion macros from SDL_timer.h.
   function SDL_MS_TO_NS (MS : Uint64) return Uint64;
   function SDL_US_TO_NS (US : Uint64) return Uint64;
   function SDL_NS_TO_MS (NS : Uint64) return Uint64;
   function SDL_NS_TO_US (NS : Uint64) return Uint64;
   function SDL_NS_TO_SECONDS (NS : Uint64) return Uint64;
"""

MANUAL_SPEC_EXTRAS["Version"] = """
   --  Version-number macros from SDL_version.h.
   function SDL_VERSIONNUM (major, minor, patch : C_Int) return C_Int;
   function SDL_VERSIONNUM_MAJOR (version : C_Int) return C_Int;
   function SDL_VERSIONNUM_MINOR (version : C_Int) return C_Int;
   function SDL_VERSIONNUM_MICRO (version : C_Int) return C_Int;
   function SDL_VERSION_ATLEAST (X, Y, Z : C_Int) return Bool;
"""

MANUAL_SPEC_EXTRAS["Video"] = """
   --  Window-position macros from SDL_video.h.
   function SDL_WINDOWPOS_UNDEFINED_DISPLAY (X : C_Int) return C_Int;
   function SDL_WINDOWPOS_CENTERED_DISPLAY (X : C_Int) return C_Int;
   function SDL_WINDOWPOS_ISUNDEFINED (X : C_Int) return Bool;
   function SDL_WINDOWPOS_ISCENTERED (X : C_Int) return Bool;
"""

MANUAL_SPEC_EXTRAS["Atomic"] = """
   --  Reference-count macros from SDL_atomic.h.
   function SDL_AtomicIncRef (a : access SDL_AtomicInt) return C_Int;
   function SDL_AtomicDecRef (a : access SDL_AtomicInt) return Bool;
"""

MANUAL_SPEC_EXTRAS["Mouse"] = """
   --  Button-mask macro from SDL_mouse.h.
   function SDL_BUTTON_MASK (X : Uint32) return Uint32;
"""

MANUAL_SPEC_EXTRAS["Keyboard"] = """
   --  Scancode-to-keycode macro from SDL_keycode.h.
   function SDL_SCANCODE_TO_KEYCODE (X : SDL_Scancode) return SDL_Keycode;
"""

MANUAL_SPEC_EXTRAS["Stdinc"] = """
   --  Header-only overflow-checked size arithmetic from SDL_stdinc.h.
   function SDL_size_mul_check_overflow
     (a : C_Size_T; b : C_Size_T; ret : access C_Size_T) return Bool;
   function SDL_size_mul_check_overflow_builtin
     (a : C_Size_T; b : C_Size_T; ret : access C_Size_T) return Bool;
   function SDL_size_add_check_overflow
     (a : C_Size_T; b : C_Size_T; ret : access C_Size_T) return Bool;
   function SDL_size_add_check_overflow_builtin
     (a : C_Size_T; b : C_Size_T; ret : access C_Size_T) return Bool;
   --  Four-character code macro from SDL_stdinc.h.
   function SDL_FOURCC (A, B, C, D : Uint8) return Uint32;
"""

MANUAL_SPEC_EXTRAS["Pixels"] = """
   --  Pixel-format and colorspace inspection macros from SDL_pixels.h.
   function SDL_PIXELFLAG (format : SDL_PixelFormat) return Uint32;
   function SDL_PIXELTYPE (format : SDL_PixelFormat) return SDL_PixelType;
   function SDL_PIXELORDER (format : SDL_PixelFormat) return Uint32;
   function SDL_PIXELLAYOUT (format : SDL_PixelFormat) return Uint32;
   function SDL_BITSPERPIXEL (format : SDL_PixelFormat) return Uint32;
   function SDL_BYTESPERPIXEL (format : SDL_PixelFormat) return Uint32;
   function SDL_ISPIXELFORMAT_FOURCC (format : SDL_PixelFormat) return Bool;
   function SDL_ISPIXELFORMAT_INDEXED (format : SDL_PixelFormat) return Bool;
   function SDL_ISPIXELFORMAT_PACKED (format : SDL_PixelFormat) return Bool;
   function SDL_ISPIXELFORMAT_ARRAY (format : SDL_PixelFormat) return Bool;
   function SDL_ISPIXELFORMAT_10BIT (format : SDL_PixelFormat) return Bool;
   function SDL_ISPIXELFORMAT_FLOAT (format : SDL_PixelFormat) return Bool;
   function SDL_ISPIXELFORMAT_ALPHA (format : SDL_PixelFormat) return Bool;
   function SDL_COLORSPACETYPE (cspace : SDL_Colorspace) return SDL_ColorType;
   function SDL_COLORSPACERANGE (cspace : SDL_Colorspace) return SDL_ColorRange;
   function SDL_COLORSPACECHROMA (cspace : SDL_Colorspace) return SDL_ChromaLocation;
   function SDL_COLORSPACEPRIMARIES (cspace : SDL_Colorspace) return SDL_ColorPrimaries;
   function SDL_COLORSPACETRANSFER (cspace : SDL_Colorspace) return SDL_TransferCharacteristics;
   function SDL_COLORSPACEMATRIX (cspace : SDL_Colorspace) return SDL_MatrixCoefficients;
   function SDL_ISCOLORSPACE_MATRIX_BT601 (cspace : SDL_Colorspace) return Bool;
   function SDL_ISCOLORSPACE_MATRIX_BT709 (cspace : SDL_Colorspace) return Bool;
   function SDL_ISCOLORSPACE_MATRIX_BT2020_NCL (cspace : SDL_Colorspace) return Bool;
   function SDL_ISCOLORSPACE_LIMITED_RANGE (cspace : SDL_Colorspace) return Bool;
   function SDL_ISCOLORSPACE_FULL_RANGE (cspace : SDL_Colorspace) return Bool;
"""

MANUAL_SPEC_EXTRAS["Audio"] = """
   --  Audio-format inspection macros from SDL_audio.h.
   function SDL_AUDIO_BITSIZE (x : SDL_AudioFormat) return C_Int;
   function SDL_AUDIO_BYTESIZE (x : SDL_AudioFormat) return C_Int;
   function SDL_AUDIO_ISFLOAT (x : SDL_AudioFormat) return Bool;
   function SDL_AUDIO_ISINT (x : SDL_AudioFormat) return Bool;
   function SDL_AUDIO_ISSIGNED (x : SDL_AudioFormat) return Bool;
   function SDL_AUDIO_ISUNSIGNED (x : SDL_AudioFormat) return Bool;
   function SDL_AUDIO_ISBIGENDIAN (x : SDL_AudioFormat) return Bool;
   function SDL_AUDIO_ISLITTLEENDIAN (x : SDL_AudioFormat) return Bool;
   function SDL_AUDIO_FRAMESIZE (spec : SDL_AudioSpec) return C_Int;
"""

MANUAL_SPEC_EXTRAS["Surface"] = """
   --  Surface lock-state macro from SDL_surface.h.
   function SDL_MUSTLOCK (S : access SDL_Surface) return Bool;
"""


def ada_ident(name: str) -> str:
    name = re.sub(r"[^A-Za-z0-9_]", "_", name)
    name = re.sub(r"__+", "_", name)
    if not name or name[0].isdigit():
        name = "X_" + name
    if name.endswith("_"):
        name += "X"
    if name.lower() in RESERVED:
        name += "_v"
    return name


def cap(name: str) -> str:
    return name[:1].upper() + name[1:]


def split_params(s: str) -> list[str]:
    s = s.strip()
    if not s or s == "void":
        return []
    parts = []
    depth = 0
    start = 0
    for i, ch in enumerate(s):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif ch == "," and depth == 0:
            parts.append(s[start:i].strip())
            start = i + 1
    parts.append(s[start:].strip())
    return [p for p in parts if p]


def parse_base(s: str):
    s = s.strip()
    tokens = [t for t in re.split(r"\s+", s) if t]
    tokens = [t for t in tokens if t not in ("const", "volatile", "restrict")]
    if not tokens:
        return ("named", "")
    if tokens[0] in ("struct", "union", "enum"):
        return ("tag", tokens[0], " ".join(tokens[1:]))
    return ("named", " ".join(tokens))


class CType:
    def __init__(self, kind, **kw):
        self.kind = kind
        self.__dict__.update(kw)

    def __repr__(self):
        return f"CType({self.kind}, {self.__dict__})"


def parse_type(qt: str) -> CType:
    q = qt.strip()
    # Function pointer type: "ret (*)(args)".
    m = re.match(r"^(.*?)\s*\(\s*\*\s*\)\s*\((.*)\)\s*$", q)
    if m:
        return CType(
            "funcptr",
            ret=m.group(1).strip(),
            params=split_params(m.group(2)),
            raw=q,
        )
    if "[" in q:
        idx = q.index("[")
        dims = [int(x) for x in re.findall(r"\[\s*(\d+)\s*\]", q[idx:])]
        return CType("array", base=parse_base(q[:idx]), dims=dims)
    stars = q.count("*")
    if stars:
        idx = q.index("*")
        return CType(
            "pointer",
            base=parse_base(q[:idx]),
            depth=stars,
            is_const=bool(re.search(r"\bconst\b", q)),
        )
    return CType("base", base=parse_base(q))


class RecordInfo:
    def __init__(self, name, header="", complete=False, union=False, opaque=False):
        self.name = name
        self.header = header
        self.complete = complete
        self.is_union = union
        self.opaque = opaque
        self.raw_fields = []  # list of (raw_field_name, raw_qt)
        self.fields = []  # list of (ada_field_name, ada_type, raw_name)
        self.anon_key = None
        self.line = None
        self.col = None
        self.size = None
        self.align = None


class CallbackInfo:
    def __init__(self, name, ret, params, synthetic=False):
        self.name = name
        self.ret = ret
        self.params = params
        self.synthetic = synthetic
        self.ada_ret = None
        self.ada_params = None


class Generator:
    def __init__(self, root: Path, out: Path, keep_temp: bool = False):
        self.root = root.resolve()
        self.out = out.resolve()
        self.keep_temp = keep_temp
        self.all_headers = sorted(
            p.name for p in (self.root / "include" / "SDL3").glob("SDL_*.h")
        )
        self.selected_headers = [
            h
            for h in self.all_headers
            if not h.startswith("SDL_test") and h not in EXCLUDED_HEADERS
        ]
        self.header_bufs = {
            h: (self.root / "include" / "SDL3" / h).read_bytes()
            for h in self.all_headers
        }
        self.records: dict[str, RecordInfo] = {}
        self.anon_map: dict[tuple[str, int, int], str] = {}
        self.enums: dict[str, dict] = {}
        self.special_subtypes: dict[str, str] = {}
        self.special_int_constants: list[tuple[str, int]] = []
        self.enum_literals: set[str] = set()
        self.callbacks: dict[str, CallbackInfo] = {}
        self.aliases: dict[str, dict] = {}  # scalar/pointer subtype aliases
        self.pointer_aliases: dict[str, dict] = {}
        self.late_aliases: dict[str, dict] = {}
        self.array_types: dict[tuple[str, tuple[int, ...]], dict] = {}
        self.extra_access_types: dict[str, str] = {}
        self.access_name_by_base: dict[str, str] = {}
        self.type_names: set[str] = set()
        self.functions = []
        self.skipped_functions = []
        self.macro_constants = []
        self.tmpdir = Path(tempfile.mkdtemp(prefix="adasdl3-gen-"))
        self.all_ast = None

    # ------------------------------------------------------------------ AST
    def header_of(self, node) -> str | None:
        name = node.get("name")
        loc = node.get("loc", {})
        off = loc.get("offset")
        if not name or off is None:
            return None
        hits = []
        nb = name.encode()
        line = loc.get("line")
        for h, buf in self.header_bufs.items():
            if buf[off : off + len(nb)] == nb:
                if line is not None:
                    try:
                        src_line = buf.splitlines()[line - 1]
                        if nb not in src_line:
                            continue
                    except Exception:
                        pass
                hits.append(h)
        if len(hits) == 1:
            return hits[0]
        if len(hits) > 1:
            # Prefer a selected, non-test header.
            sel = [h for h in hits if h in self.selected_headers]
            if len(sel) == 1:
                return sel[0]
            return sel[0] if sel else hits[0]
        return None

    def run_tool(self):
        src = self.tmpdir / "sdl_all.c"
        src.write_text(
            "#define SDL_MAIN_HANDLED 1\n"
            "#include <SDL3/SDL.h>\n"
            "#include <SDL3/SDL_main.h>\n"
            "#include <SDL3/SDL_vulkan.h>\n"
        )
        inc = [
            f"-I{self.root / 'include'}",
            f"-I{self.root / 'build' / 'include-config-relwithdebinfo'}",
            f"-I{self.root / 'build' / 'include-revision'}",
        ]
        ast_file = self.tmpdir / "ast.json"
        with ast_file.open("wb") as f:
            subprocess.run(
                [
                    "clang",
                    *inc,
                    "-x",
                    "c",
                    "-std=c11",
                    "-Xclang",
                    "-ast-dump=json",
                    "-fsyntax-only",
                    str(src),
                ],
                stdout=f,
                check=True,
            )
        self.all_ast = json.loads(ast_file.read_text())

        macro_txt = subprocess.check_output(
            ["clang", *inc, "-dM", "-E", "-x", "c", str(src)], text=True
        )
        self.active_macros = {}
        for line in macro_txt.splitlines():
            m = re.match(r"#define (SDL_[A-Za-z0-9_]+)(\(([^)]*)\))?[ \t]*(.*)", line)
            if m and m.group(2) is None:
                self.active_macros[m.group(1)] = m.group(4).strip()

        layout_txt = subprocess.check_output(
            [
                "clang",
                *inc,
                "-x",
                "c",
                "-std=c11",
                "-fsyntax-only",
                "-Xclang",
                "-fdump-record-layouts-complete",
                str(src),
            ],
            stderr=subprocess.STDOUT,
            text=True,
        )
        self.parse_layouts(layout_txt)

    def parse_layouts(self, text: str):
        self.layouts = []
        cur = None
        for line in text.splitlines():
            if line.startswith("*** Dumping AST Record Layout"):
                cur = {"title": None, "size": None, "align": None}
                self.layouts.append(cur)
                continue
            if cur is None:
                continue
            ms = re.match(r"^\s*\|(.*)$", line)
            if ms:
                after = ms.group(1)
                if after.lstrip().startswith("[sizeof="):
                    sm = re.search(r"sizeof=(\d+), align=(\d+)", after)
                    if sm:
                        cur["size"] = int(sm.group(1))
                        cur["align"] = int(sm.group(2))
                continue
            m = re.match(r"^\s*(\d+) \|(.*)$", line)
            if m:
                after = m.group(2)
                if cur["title"] is None and after.startswith(" "):
                    # Title line has one space after '|'; members have >= 3.
                    if not after.startswith("   "):
                        cur["title"] = after.strip()
                continue
        self.layout_by_title = {}
        self.layout_by_anon = {}
        for b in self.layouts:
            t = b.get("title")
            if not t:
                continue
            self.layout_by_title[t] = b
            am = re.search(r"\(unnamed at ([^:()]+):(\d+):(\d+)\)", t)
            if am:
                key = (Path(am.group(1)).name, int(am.group(2)), int(am.group(3)))
                self.layout_by_anon[key] = b

    # ---------------------------------------------------------- model build
    def build_model(self):
        self.run_tool()
        self.collect_enums()
        self.collect_records()
        self.collect_typedefs()
        self.resolve_record_fields()
        self.resolve_callback_signatures()
        # Function parsing after all aliases/records are known.
        self.collect_functions()
        self.collect_macros()
        self.assign_record_layouts()
        self.validate_type_names()

    def collect_enums(self):
        for n in self.all_ast["inner"]:
            if n.get("kind") != "EnumDecl" or not n.get("name"):
                continue
            h = self.header_of(n)
            if not h or h not in self.selected_headers:
                continue
            name = n["name"]
            if not name.startswith("SDL_") or name == "SDL_DUMMY_ENUM":
                continue
            vals = []
            prev = -1

            def find_const_value(x):
                if isinstance(x, dict):
                    if x.get("kind") == "ConstantExpr" and "value" in x:
                        return int(x["value"])
                    for v in x.values():
                        r = find_const_value(v)
                        if r is not None:
                            return r
                elif isinstance(x, list):
                    for v in x:
                        r = find_const_value(v)
                        if r is not None:
                            return r
                return None

            for c in n.get("inner", []):
                if c.get("kind") != "EnumConstantDecl":
                    continue
                v = find_const_value(c.get("inner", []))
                if v is None:
                    v = prev + 1
                prev = v
                vals.append((c["name"], v))
            if not vals:
                continue
            if name == "SDL_EventType":
                # SDL3's event dispatch API and SDL_Event.type are explicitly
                # Uint32 (to allow user-defined event numbers), while event
                # structs use SDL_EventType.  Modeling this particular C enum
                # as a Uint32 subtype with integer constants makes all event
                # comparisons and calls directly usable without conversions.
                self.special_subtypes[name] = "Uint32"
                self.type_names.add(name)
                for nm, v in vals:
                    self.special_int_constants.append((nm, v))
                    self.enum_literals.add(nm)
                continue
            # Ada enumeration representation values must be strictly
            # increasing.  C enums may contain several names for one value
            # (endianness aliases, FIRST/LAST aliases, ...): keep the first
            # name as the literals and expose the remaining names as typed
            # constants of the enumeration.
            rep_for_value = {}
            aliases = []
            for nm, v in vals:
                if v in rep_for_value:
                    aliases.append((nm, rep_for_value[v]))
                else:
                    rep_for_value[v] = nm
            lit_values = sorted(rep_for_value.items(), key=lambda kv: kv[0])
            lits = [(nm, v) for v, nm in lit_values]
            self.enums[name] = {
                "header": h,
                "lits": lits,
                "aliases": aliases,
                "original": vals,
            }
            self.enum_literals.update(nm for nm, _ in lits)
            for nm, _ in aliases:
                self.enum_literals.add(nm)
            self.type_names.add(name)

    def collect_records(self):
        def add_record(ada, header, complete, union, node=None, parent=None):
            if ada not in self.records:
                self.records[ada] = RecordInfo(ada, header=header)
            r = self.records[ada]
            r.header = header or r.header
            r.is_union = union
            if complete:
                r.complete = True
                r.opaque = False
                if node is not None:
                    loc = node.get("loc", {})
                    r.line = loc.get("line")
                    r.col = loc.get("col")
                    r.raw_fields = []
                    inner = node.get("inner", [])
                    for idx, child in enumerate(inner):
                        if child.get("kind") == "FieldDecl":
                            qt = child.get("type", {}).get("qualType", "")
                            r.raw_fields.append((child.get("name") or "", qt))
                self.type_names.add(ada)
            else:
                if not r.complete:
                    r.opaque = True
                self.type_names.add(ada)
            return r

        def visit(node, header, parent_ada=None, field_name=None):
            if node.get("kind") != "RecordDecl":
                return
            name = node.get("name")
            complete = bool(node.get("completeDefinition"))
            union = node.get("tagUsed") == "union"
            if name:
                if name.startswith("_"):
                    return
                if not name.startswith("SDL_"):
                    return
                ada = name
            else:
                if parent_ada is None or not complete:
                    return
                loc = node.get("loc", {})
                line, col = loc.get("line"), loc.get("col")
                if field_name is None or line is None:
                    return
                ada = f"{parent_ada}_{cap(field_name)}"
                self.anon_map[(header, line, col)] = ada
            rec = add_record(ada, header, complete, union, node)
            if not complete:
                return
            inner = node.get("inner", [])
            # Recurse into nested anonymous records, naming them from the
            # following field declaration.
            for idx, child in enumerate(inner):
                if child.get("kind") == "RecordDecl" and not child.get("name"):
                    fname = None
                    for nxt in inner[idx + 1 :]:
                        if nxt.get("kind") == "FieldDecl":
                            fname = nxt.get("name")
                            break
                    if fname:
                        visit(child, header, ada, fname)
            # Also recurse into nested *named* records, if any.
            for child in inner:
                if child.get("kind") == "RecordDecl" and child.get("name"):
                    visit(child, header)

        for n in self.all_ast["inner"]:
            if n.get("kind") != "RecordDecl":
                continue
            h = self.header_of(n)
            if not h or h not in self.selected_headers:
                continue
            name = n.get("name")
            if not name or not name.startswith("SDL_"):
                continue
            # Prefer a complete definition when the same tag appears twice.
            if name in self.records and self.records[name].complete and not n.get("completeDefinition"):
                continue
            visit(n, h)
        # Public types with no useful body are excluded.
        for skip in ("SDL_alignment_test",):
            self.records.pop(skip, None)
            self.type_names.discard(skip)

    def _raw_typedef_nodes(self):
        nodes = {}
        for n in self.all_ast["inner"]:
            if n.get("kind") != "TypedefDecl" or not n.get("name"):
                continue
            h = self.header_of(n)
            name = n["name"]
            if h and h in self.selected_headers:
                if name.startswith("SDL_") or name in ("XEvent",):
                    nodes.setdefault(name, (n, h))
            elif name in ("VkInstance", "VkPhysicalDevice", "VkSurfaceKHR"):
                nodes[name] = (n, "SDL_vulkan.h")
        return nodes

    def collect_typedefs(self):
        raw_nodes = self._raw_typedef_nodes()
        self.raw_typedefs = raw_nodes

        # XEvent is an opaque union defined in Xlib; expose just its tag name.
        xev = raw_nodes.get("XEvent")
        if xev:
            self.records["XEvent"] = RecordInfo("XEvent", "SDL_system.h", opaque=True, union=True)
            self.type_names.add("XEvent")

        for name, (n, h) in raw_nodes.items():
            if name == "XEvent":
                continue
            qt = n.get("type", {}).get("qualType", "").strip()
            if not name.startswith("SDL_") and name not in (
                "VkInstance",
                "VkPhysicalDevice",
                "VkSurfaceKHR",
            ):
                continue
            if name in PRIMITIVE_TYPEDEFS:
                continue
            if name in ("SDL_DUMMY_ENUM", "SDL_alignment_test"):
                continue
            if name in self.records or name in self.enums:
                # typedef struct/enum/union with the same name: already handled
                continue
            if qt.startswith("struct ") or qt.startswith("union ") or qt.startswith("enum "):
                toks = qt.split()
                tag = toks[0]
                target = " ".join(toks[1:])
                if target == name:
                    continue
                if tag == "enum" and target in self.enums:
                    self.aliases[name] = {"kind": "subtype", "target": target, "header": h}
                    self.type_names.add(name)
                    continue
            ct = parse_type(qt)
            if ct.kind == "funcptr":
                if name == "SDL_FunctionPointer":
                    self.aliases[name] = {"kind": "subtype", "target": "Void_Pointer", "header": h}
                    self.type_names.add(name)
                else:
                    self.callbacks[name] = CallbackInfo(name, ct.ret, ct.params)
                    self.type_names.add(name)
                continue
            if ct.kind == "pointer":
                if ct.depth >= 2:
                    self.aliases[name] = {"kind": "subtype", "target": "Void_Pointer", "header": h}
                    self.type_names.add(name)
                    continue
                b = ct.base
                if b[0] == "named" and b[1] in ("void",):
                    self.aliases[name] = {"kind": "subtype", "target": "Void_Pointer", "header": h}
                    self.type_names.add(name)
                    continue
                if b[0] == "named" and b[1] == "char":
                    self.aliases[name] = {"kind": "subtype", "target": "C_String", "header": h}
                    self.type_names.add(name)
                    continue
                # pointer to struct/union -> access type alias
                if b[0] == "tag" or (b[0] == "named" and b[1] not in PRIM_MAP):
                    if b[0] == "tag":
                        target = b[2]
                        # _XEvent is hidden behind XEvent; no such use expected.
                    else:
                        target = b[1]
                    if target.startswith("_"):
                        continue
                    if target not in self.records:
                        self.records[target] = RecordInfo(target, h, opaque=True)
                        self.type_names.add(target)
                    self.pointer_aliases[name] = {"target": target, "header": h}
                    self.type_names.add(name)
                    continue
                # pointer to primitive (unlikely typedef except void handled)
                target = PRIM_MAP.get(b[1], b[1])
                self.aliases[name] = {
                    "kind": "subtype",
                    "target": f"{target}_Access",
                    "header": h,
                }
                self.type_names.add(name)
                continue
            if ct.kind == "array":
                # No public array typedefs currently; skip safely.
                continue
            # plain scalar / named type alias
            b = ct.base
            if b[0] == "tag":
                if b[1] == "enum" and b[2] in self.enums:
                    target = b[2]
                elif b[1] in ("struct", "union") and b[2] in self.records:
                    target = b[2]
                else:
                    target = b[2]
            else:
                nm = b[1]
                if nm in PRIM_MAP:
                    target = PRIM_MAP[nm]
                elif nm in self.records or nm in self.enums or nm in self.callbacks:
                    target = nm
                else:
                    # Unknown type: ignore rather than emit invalid Ada.
                    print(f"warning: unknown typedef target {name} = {qt}", file=sys.stderr)
                    continue
            info = {"kind": "subtype", "target": target, "header": h}
            if target in self.records:
                self.late_aliases[name] = info
            else:
                self.aliases[name] = info
            self.type_names.add(name)

    # --------------------------------------------------------- type mapping
    def resolve_named_type(self, base, context=""):
        if base[0] == "tag":
            kind, name = base[1], base[2]
            if kind == "enum":
                if name not in self.enums:
                    raise ValueError(f"unknown enum {name}")
                return name
            # struct/union tag
            if name.startswith("_"):
                raise ValueError(f"internal tag {name}")
            if name not in self.records:
                self.records[name] = RecordInfo(name, opaque=True)
                self.type_names.add(name)
            return name
        name = base[1]
        if name in PRIM_MAP:
            if name == "void":
                return "Void"
            return PRIM_MAP[name]
        if (
            name in self.records
            or name in self.enums
            or name in self.special_subtypes
            or name in self.aliases
            or name in self.pointer_aliases
            or name in self.late_aliases
            or name in self.callbacks
        ):
            return name
        raise ValueError(f"unknown named type {name!r} in context {context}")

    def access_name(self, ada_type):
        if ada_type in self.records:
            return ada_type + "_Access"
        if ada_type not in self.extra_access_types:
            name = ada_type + "_Access"
            if name in self.type_names:
                name += "_Ptr"
            self.extra_access_types[ada_type] = name
            self.access_name_by_base[ada_type] = name
        return self.extra_access_types[ada_type]

    def map_pointer(self, ct, context):
        if ct.depth >= 2:
            return "Void_Pointer"
        b = ct.base
        bname = b[1] if b[0] == "named" else None
        if bname == "void":
            return "Void_Pointer"
        if bname == "char":
            return "C_String"
        if bname == "wchar_t":
            if context in ("param", "callback_param"):
                return ("access constant C_Wchar_T" if ct.is_const else "access C_Wchar_T")
            return self.access_name("C_Wchar_T")
        if b[0] == "named" and b[1] == "void":
            return "Void_Pointer"
        ada = self.resolve_named_type(b, context)
        if context in ("param", "callback_param"):
            if ada == "Void":
                return "Void_Pointer"
            return ("access constant " if ct.is_const else "access ") + ada
        # return / field / callback return: need a named access type
        if ada == "Void":
            return "Void_Pointer"
        return self.access_name(ada)

    def map_ctype(self, ct, context, field_name=""):
        if ct.kind == "base":
            return self.resolve_named_type(ct.base, context)
        if ct.kind == "pointer":
            return self.map_pointer(ct, context)
        if ct.kind == "array":
            elem = self.resolve_named_type(ct.base, context)
            dims = tuple(ct.dims)
            key = (elem, dims)
            if key not in self.array_types:
                base = elem
                nm = f"{base}_Array_" + "x".join(str(d) for d in dims)
                if nm in self.type_names:
                    nm += "_T"
                self.array_types[key] = {"name": nm, "elem": elem, "dims": dims}
                self.type_names.add(nm)
            return self.array_types[key]["name"]
        if ct.kind == "funcptr":
            # Inline function pointer field: synthesise a callback type.
            if not field_name:
                raise ValueError("unnamed inline function pointer")
            nm = field_name + "_Callback"
            if nm in self.callbacks:
                return nm
            self.callbacks[nm] = CallbackInfo(nm, ct.ret, ct.params, synthetic=True)
            self.type_names.add(nm)
            return nm
        raise ValueError(f"bad CType {ct}")

    def resolve_anonymous_field_type(self, rec, raw_name, raw_qt):
        # Anonymous union/struct fields have an "unnamed at file:line:col" in
        # their desugared spelling.  Find the nested synthetic record by source
        # coordinates.
        qt = raw_qt.strip()
        if "unnamed" in qt:
            m = re.search(r"at ([^:()]+):(\d+):(\d+)\)", qt)
            if m:
                key = (Path(m.group(1)).name, int(m.group(2)), int(m.group(3)))
                if key in self.anon_map:
                    target = self.anon_map[key]
                    if qt.endswith("*"):
                        return self.access_name(target)
                    return target
        raise ValueError(f"cannot resolve anonymous type {qt!r} in {rec.name}")

    def resolve_record_fields(self):
        # Make sure all record type names exist before mapping.
        for r in list(self.records.values()):
            if not r.complete:
                continue
            fields = []
            for raw_name, raw_qt in r.raw_fields:
                fname = ada_ident(raw_name) if raw_name else "anon"
                if "unnamed" in raw_qt:
                    ada = self.resolve_anonymous_field_type(r, raw_name, raw_qt)
                else:
                    ct = parse_type(raw_qt)
                    field_ctx_name = f"{r.name}_{raw_name}_Callback" if ct.kind == "funcptr" else ""
                    if ct.kind == "funcptr":
                        # Callback type name uses the C field spelling.
                        cbname = f"{r.name}_{raw_name}_Callback"
                        if cbname not in self.callbacks:
                            self.callbacks[cbname] = CallbackInfo(cbname, ct.ret, ct.params, synthetic=True)
                            self.type_names.add(cbname)
                        ada = cbname
                    else:
                        ada = self.map_ctype(ct, "field")
                fields.append((fname, ada, raw_name))
            r.fields = fields

    def map_func_type(self, raw_qt, context):
        ct = parse_type(raw_qt)
        if ct.kind == "funcptr":
            # Direct function pointer type: synthesize callback.
            raise ValueError(f"bare function pointer {raw_qt}")
        return self.map_ctype(ct, context)

    def resolve_callback_signatures(self):
        for name, cb in self.callbacks.items():
            ret_ct = parse_type(cb.ret) if cb.ret.strip() != "void" else None
            if ret_ct is None:
                cb.ada_ret = None
            else:
                cb.ada_ret = self.map_ctype(ret_ct, "callback_return")
            params = []
            for i, p in enumerate(cb.params):
                pct = parse_type(p)
                if pct.kind == "funcptr":
                    raise ValueError(f"nested function pointer in callback {name}: {p}")
                params.append((f"arg{i+1}", self.map_ctype(pct, "callback_param")))
            cb.ada_params = params

    def collect_functions(self):
        seen = set()
        self.functions = []
        self.inline_functions = []
        self.variadic_functions = []
        for n in self.all_ast["inner"]:
            if n.get("kind") != "FunctionDecl" or not n.get("name"):
                continue
            name = n["name"]
            if not name.startswith("SDL_"):
                continue
            h = self.header_of(n)
            if not h or h not in self.selected_headers:
                continue
            if name in seen:
                continue
            seen.add(name)
            has_body = any(c.get("kind") == "CompoundStmt" for c in n.get("inner", []))
            variadic = bool(n.get("variadic"))
            qt = n.get("type", {}).get("qualType", "")
            raw_params = []
            for c in n.get("inner", []):
                if c.get("kind") == "ParmVarDecl":
                    raw_params.append(
                        (c.get("name") or "", c.get("type", {}).get("qualType", ""))
                    )
            if has_body:
                self.inline_functions.append((h, name, qt))
                continue
            if variadic or "va_list" in qt or any("va_list" in p for _, p in raw_params):
                self.variadic_functions.append((h, name, qt))
                continue
            if name == "SDL_main":
                # Header declares SDL_main, but on Unix SDL_main is only a
                # macro entry-point wrapper, not a library symbol.
                self.skipped_functions.append((h, name, "no library symbol on this platform"))
                continue
            ret_raw = qt.split("(", 1)[0].strip()
            if ret_raw == "void":
                ada_ret = None
            else:
                ada_ret = self.map_func_type(ret_raw, "return")
            params = []
            used = set()
            for i, (pn, pqt) in enumerate(raw_params):
                if pqt.strip() == "void":
                    continue
                an = ada_ident(pn) if pn else f"arg{i+1}"
                base = an
                k = 2
                while an.lower() in used:
                    an = f"{base}_{k}"
                    k += 1
                used.add(an.lower())
                params.append((an, self.map_func_type(pqt, "param")))
            pkg = HEADER_PKG.get(h)
            if pkg is None:
                self.skipped_functions.append((h, name, "no package mapping"))
                continue
            self.functions.append(
                {
                    "name": name,
                    "header": h,
                    "pkg": pkg,
                    "ret": ada_ret,
                    "params": params,
                    "raw_ret": ret_raw,
                }
            )

    def assign_record_layouts(self):
        # Clang's layout dump gives the authoritative C sizeof/alignof.  We
        # emit explicit size and alignment clauses so Ada record sizes include
        # C tail padding (GNAT's 'Size for a Convention C record otherwise
        # reports the end of the last component without rounding up).
        for r in self.records.values():
            if not r.complete:
                continue
            layout = None
            if r.line is not None and (r.header, r.line, r.col) in self.layout_by_anon:
                layout = self.layout_by_anon[(r.header, r.line, r.col)]
            kind = "union" if r.is_union else "struct"
            if layout is None:
                layout = self.layout_by_title.get(f"{kind} {r.name}")
            if layout is None:
                for t, b in self.layout_by_title.items():
                    if t.startswith(kind + " ") and t.split()[-1] == r.name:
                        layout = b
                        break
            if layout is None or layout["size"] is None:
                raise ValueError(f"no layout for {kind} {r.name}")
            r.size = layout["size"]
            r.align = layout["align"]

    def validate_type_names(self):
        # Detect accidental collisions among generated declarations.
        # Enum literals live in the root package namespace and must not clash
        # with constants; checked later when macros are collected.
        pass

    # -------------------------------------------------------------- macros
    def collect_macros(self):
        # Raw object-like macro names from selected public headers.
        raw = {}
        for h in sorted(MACRO_HEADERS):
            txt = (self.root / "include" / "SDL3" / h).read_text(errors="replace")
            for line in txt.splitlines():
                m = re.match(r"^[ \t]*#[ \t]*define[ \t]+(SDL_[A-Za-z0-9_]+)([ \t]+.*|)$", line)
                if not m:
                    continue
                rest = m.group(2)
                if rest.startswith("("):
                    continue
                raw[m.group(1)] = h

        internal_re = re.compile(
            r"(_h_$|_H_$|_renamed_|_deprecated_|^SDL_(ACQUIRE|RELEASE|TRY|ASSERT_|ALLOC_SIZE|ALIGNED|ANALYZER|ARRAYPARAM|BEGIN|END|CONST|DECLSPEC|DEPRECATED|FORCE_INLINE|FUNCTION|INLINE|MAYBE_UNUSED|MALLOC|NORETURN|PRINTF|SCANF|WPRINTF|THREAD_ANNOTATION|NOINLINE|RESTRICT|STATIC|UNUSED|PRI|SDLMAIN|COMPILE|TARGET|WCHAR|ICONV|INCLUDE|NOLONGLONG|SIZE_MAX|BYTEORDER|LIL_ENDIAN|BIG_ENDIAN|HAS_|DUMMY_))"
        )

        strings = []
        ints = []
        floats = []
        for name, h in raw.items():
            if name in MACRO_NAME_DENY or internal_re.search(name):
                continue
            if name not in self.active_macros:
                continue
            val = self.active_macros[name].strip()
            if not val:
                continue
            if name in self.enum_literals or name in self.type_names:
                continue
            # Pure C string literal(s).
            if '"' in val:
                lits = re.findall(r'"((?:\\.|[^"\\])*)"', val)
                if lits and re.fullmatch(r'(?:\s*"(?:\\.|[^"\\])*")+\s*', val):
                    s = "".join(self.decode_c_string(x) for x in lits)
                    strings.append((name, s, h))
                continue
            if val == "NULL" or "NULL" in val:
                continue
            # Float literal detection.
            is_float = bool(
                re.search(r"(?<![\w.])(?:\d+\.\d*|\.\d+|\d+[eE][+-]?\d+)(?:[fF]|[lL])?(?![\w.])", val)
            ) or name in (
                "SDL_FLT_EPSILON",
                "SDL_ALPHA_OPAQUE_FLOAT",
                "SDL_ALPHA_TRANSPARENT_FLOAT",
                "SDL_STANDARD_GRAVITY",
            )
            (floats if is_float else ints).append((name, val, h))

        self.eval_numeric_macros(ints, floats)
        all_macros = []
        all_macros.extend((n, "int", v, h) for n, v, h in self.int_values)
        all_macros.extend((n, "float", v, h) for n, v, h in self.float_values)
        all_macros.extend((n, "string", v, h) for n, v, h in strings)
        self.macro_constants = all_macros

    @staticmethod
    def decode_c_string(s: str) -> str:
        out = []
        i = 0
        simple = {
            "n": "\n",
            "t": "\t",
            "r": "\r",
            "\\": "\\",
            '"': '"',
            "'": "'",
            "?": "?",
            "a": "\a",
            "b": "\b",
            "f": "\f",
            "v": "\v",
            "0": "\0",
        }
        while i < len(s):
            ch = s[i]
            if ch != "\\":
                out.append(ch)
                i += 1
                continue
            i += 1
            if i >= len(s):
                break
            c = s[i]
            if c == "x":
                j = i + 1
                ds = ""
                while j < len(s) and s[j] in "0123456789abcdefABCDEF":
                    ds += s[j]
                    j += 1
                out.append(chr(int(ds, 16)) if ds else "x")
                i = j
            elif c in "01234567":
                j = i
                ds = ""
                while j < len(s) and len(ds) < 3 and s[j] in "01234567":
                    ds += s[j]
                    j += 1
                out.append(chr(int(ds, 8)))
                i = j
            else:
                out.append(simple.get(c, c))
                i += 1
        return "".join(out)

    def eval_numeric_macros(self, ints, floats):
        """Evaluate C constant macros using a generated C program.

        Lines that fail to compile are dropped iteratively; this keeps only
        true integer/real constant expressions.
        """
        self.int_values = []
        self.float_values = []
        if not ints and not floats:
            return
        eval_c = self.tmpdir / "eval.c"
        eval_bin = self.tmpdir / "eval"
        inc = [
            f"-I{self.root / 'include'}",
            f"-I{self.root / 'build' / 'include-config-relwithdebinfo'}",
            f"-I{self.root / 'build' / 'include-revision'}",
        ]
        active_ints = list(ints)
        active_floats = list(floats)
        # Iteratively compile, removing lines that fail.
        for _ in range(20):
            lines = [
                "#define SDL_MAIN_HANDLED 1",
                "#include <SDL3/SDL.h>",
                "#include <SDL3/SDL_main.h>",
                "#include <SDL3/SDL_vulkan.h>",
                "#include <stdio.h>",
                "int main(void) {",
            ]
            kind_by_idx = {}
            for i, (n, v, h) in enumerate(active_ints):
                idx = len(lines)
                kind_by_idx[idx] = ("i", i)
                lines.append(
                    f'printf("{idx}\\t%lld\\t%llu\\n", (long long)({n}), (unsigned long long)({n}));'
                )
            for j, (n, v, h) in enumerate(active_floats):
                idx = len(lines)
                kind_by_idx[idx] = ("f", j)
                lines.append(f'printf("{idx}\\t%.17g\\n", (double)({n}));')
            lines.append("return 0; }")
            eval_c.write_text("\n".join(lines) + "\n")
            p = subprocess.run(
                ["clang", *inc, "-std=c11", "-w", str(eval_c), "-o", str(eval_bin)],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            if p.returncode == 0:
                break
            bad_lines = set(int(x) for x in re.findall(rf"{re.escape(str(eval_c))}:(\d+):", p.stderr))
            if not bad_lines:
                # Could not map errors; give up on numeric macros.
                print("warning: numeric macro eval failed:\n" + p.stderr[:2000], file=sys.stderr)
                return
            bad_i = set()
            bad_f = set()
            # Source line numbers are 1-based; our idx values are 0-based line indices.
            for ln in bad_lines:
                zero = ln - 1
                if zero in kind_by_idx:
                    kind, pos = kind_by_idx[zero]
                    (bad_i if kind == "i" else bad_f).add(pos)
            if not bad_i and not bad_f:
                # Errors point at preprocessor/include lines; drop nothing useful.
                print("warning: numeric macro eval failed:\n" + p.stderr[:2000], file=sys.stderr)
                return
            active_ints = [x for k, x in enumerate(active_ints) if k not in bad_i]
            active_floats = [x for k, x in enumerate(active_floats) if k not in bad_f]
        else:
            print("warning: too many eval retries", file=sys.stderr)
            return

        out = subprocess.check_output([str(eval_bin)], text=True)
        results = {}
        for line in out.splitlines():
            parts = line.split("\t")
            results[int(parts[0])] = parts[1:]
        for i, (n, v, h) in enumerate(active_ints):
            # find printed line by matching? We didn't store final line indices.
            pass
        # Re-run with stable ids to retrieve values cleanly.
        results = {}
        lines = [
            "#define SDL_MAIN_HANDLED 1",
            "#include <SDL3/SDL.h>",
            "#include <SDL3/SDL_main.h>",
            "#include <SDL3/SDL_vulkan.h>",
            "#include <stdio.h>",
            "int main(void) {",
        ]
        for i, (n, v, h) in enumerate(active_ints):
            lines.append(
                f'printf("i{i}\\t%lld\\t%llu\\n", (long long)({n}), (unsigned long long)({n}));'
            )
        for j, (n, v, h) in enumerate(active_floats):
            lines.append(f'printf("f{j}\\t%.17g\\n", (double)({n}));')
        lines.append("return 0; }")
        eval_c.write_text("\n".join(lines) + "\n")
        subprocess.run(
            ["clang", *inc, "-std=c11", "-w", str(eval_c), "-o", str(eval_bin)], check=True
        )
        out = subprocess.check_output([str(eval_bin)], text=True)
        for line in out.splitlines():
            a = line.split("\t")
            results[a[0]] = a[1:]
        for i, (n, v, h) in enumerate(active_ints):
            sr = results.get(f"i{i}")
            if not sr:
                continue
            signed = int(sr[0])
            unsigned = int(sr[1])
            raw_val = v
            if signed < 0 and unsigned > 2**63:
                # Recover the signedness of the original C expression.  A
                # plain negative literal or signed cast stays negative; an
                # unsigned type name or U/L suffix makes it a modular value.
                unsigned_hint = ("UINT" in n) or bool(
                    re.search(
                        r"\b(?:Uint\d+|uint\d+_t|unsigned|UINT\d+_C|SDL_UINT\d+_C)\b|"
                        r"SDL_[A-Za-z0-9_]*ID\b|"
                        r"\b(?:[A-Za-z0-9_]+Flags|PropertiesID)\b|"
                        r"\b(?:0[xX][0-9A-Fa-f]+|\d+)[uU](?:ll|LL)?\b",
                        raw_val,
                    )
                )
                value = unsigned if unsigned_hint else signed
            else:
                value = signed
            self.int_values.append((n, value, h))
        for j, (n, v, h) in enumerate(active_floats):
            sr = results.get(f"f{j}")
            if not sr:
                continue
            self.float_values.append((n, sr[0], h))

    # --------------------------------------------------------------- output
    def emit(self):
        self.out.mkdir(parents=True, exist_ok=True)
        self.emit_root()
        self.emit_packages()

    def root_header_lines(self):
        return [
            "--  AdaSdl3 - Ada 2012 binding to SDL3",
            "--  Generated by tools/generate_bindings.py.  Do not edit by hand.",
            "--  SDL3 version: 3.4.4",
            "",
            "with Interfaces.C;",
            "with Interfaces.C.Strings;",
            "with System;",
            "with System.Storage_Elements;",
            "",
            "package Adasdl3 is",
            "   pragma Preelaborate;",
            "",
            "   --  C scalar types used by the binding.",
            "   subtype C_Char is Interfaces.C.char;",
            "   subtype C_Signed_Char is Interfaces.C.signed_char;",
            "   subtype C_Unsigned_Char is Interfaces.C.unsigned_char;",
            "   subtype C_Short is Interfaces.C.short;",
            "   subtype C_Unsigned_Short is Interfaces.C.unsigned_short;",
            "   subtype C_Int is Interfaces.C.int;",
            "   subtype C_Unsigned is Interfaces.C.unsigned;",
            "   subtype C_Long is Interfaces.C.long;",
            "   subtype C_Unsigned_Long is Interfaces.C.unsigned_long;",
            "   subtype C_Long_Long is Interfaces.C.long_long;",
            "   subtype C_Unsigned_Long_Long is Interfaces.C.unsigned_long_long;",
            "   subtype C_Float is Interfaces.C.C_float;",
            "   subtype C_Double is Interfaces.C.double;",
            "   subtype C_Long_Double is Interfaces.C.long_double;",
            "   subtype C_Size_T is Interfaces.C.size_t;",
            "   subtype C_Ptrdiff_T is Interfaces.C.ptrdiff_t;",
            "   subtype C_Intptr_T is Interfaces.C.ptrdiff_t;",
            "   subtype C_Uintptr_T is System.Storage_Elements.Integer_Address;",
            "   subtype C_Wchar_T is Interfaces.C.wchar_t;",
            "   subtype Void_Pointer is System.Address;",
            "   subtype C_String is Interfaces.C.Strings.chars_ptr;",
            "",
            "   --  C bool.  Standard Boolean has an 8-bit Object_Size on GNAT and",
            "   --  is ABI-compatible with C99 _Bool; Bool is an alias for clarity.",
            "   subtype Bool is Boolean;",
            "",
            "   --  SDL fixed-width integer types.",
            "   subtype Uint8 is Interfaces.Unsigned_8;",
            "   subtype Uint16 is Interfaces.Unsigned_16;",
            "   subtype Uint32 is Interfaces.Unsigned_32;",
            "   subtype Uint64 is Interfaces.Unsigned_64;",
            "   subtype Sint8 is Interfaces.Integer_8;",
            "   subtype Sint16 is Interfaces.Integer_16;",
            "   subtype Sint32 is Interfaces.Integer_32;",
            "   subtype Sint64 is Interfaces.Integer_64;",
            "",
        ]

    def emit_root(self):
        L = self.root_header_lines()

        # Early scalar typedef aliases (may reference primitives/early aliases).
        L.append("   --  SDL scalar and handle typedefs.")
        emitted_aliases = set()
        # Iterate until no progress to honour simple alias dependencies.
        pending = {
            k: v
            for k, v in self.aliases.items()
            if v["kind"] == "subtype"
            and v["target"] not in ("Void_Pointer", "C_String")
            and not v["target"].endswith("_Access")
        }
        # Include pointer aliases that map to Void_Pointer/C_String as simple subtypes.
        for k, v in self.aliases.items():
            if v["kind"] == "subtype" and k not in pending:
                pending[k] = v
        # Scalar aliases may depend on other scalar aliases.
        changed = True
        while changed:
            changed = False
            for k in list(pending):
                target = pending[k]["target"]
                if target in ("Void_Pointer", "C_String", "PRIMITIVE") or target in PRIM_MAP.values():
                    ok = True
                elif target.endswith("_Access"):
                    ok = False
                elif target in emitted_aliases or target in PRIM_MAP.values():
                    ok = True
                elif target in self.aliases:
                    ok = False
                else:
                    ok = target not in self.aliases
                if ok:
                    L.append(f"   subtype {k} is {target};")
                    emitted_aliases.add(k)
                    del pending[k]
                    changed = True
                elif target in emitted_aliases:
                    L.append(f"   subtype {k} is {target};")
                    emitted_aliases.add(k)
                    del pending[k]
                    changed = True
        for k in pending:
            target = pending[k]["target"]
            if target.endswith("_Access"):
                continue
            L.append(f"   subtype {k} is {target};")
            emitted_aliases.add(k)
        for name, target in self.special_subtypes.items():
            L.append(f"   subtype {name} is {target};")
        L.append("")

        # Enums.
        L.append("   --  C enumerations.")
        for name, info in self.enums.items():
            lits = info["lits"]
            lit_names = [nome for nome, _ in lits]
            # Wrap long enumeration declarations.
            L.append(f"   type {name} is")
            line = "     ("
            for i, ln in enumerate(lit_names):
                piece = ln + ("," if i < len(lit_names) - 1 else ");")
                if len(line) + len(piece) + 1 > 100:
                    L.append(line)
                    line = "      " + piece
                else:
                    line += (" " if line != "     (" else "") + piece
            if line.strip():
                L.append(line)
            L.append(f"   for {name} use")
            line = "     ("
            for i, (ln, v) in enumerate(lits):
                if v < 0:
                    vs = f"-{abs(v)}"
                else:
                    vs = str(v)
                piece = f"{ln} => {vs}" + ("," if i < len(lits) - 1 else ");")
                if len(line) + len(piece) + 1 > 100:
                    L.append(line)
                    line = "      " + piece
                else:
                    line += (" " if line != "     (" else "") + piece
            if line.strip():
                L.append(line)
            L.append(f"   for {name}'Size use 32;")
            for alias_name, target_name in info.get("aliases", []):
                L.append(
                    f"   {alias_name} : constant {name} := {target_name};"
                )
            L.append("")
        # Synthetic discriminant enums for C unions.
        union_records = [
            r
            for r in self.records.values()
            if r.complete and r.is_union
        ]
        union_disc = {}
        for r in union_records:
            disc_type = f"{r.name}_Field"
            union_disc[r.name] = disc_type
            lits = []
            for _, _, raw_name in r.fields:
                lits.append(f"{r.name.upper()}_FIELD_{ada_ident(raw_name).upper()}")
            # Ensure uniqueness in the unlikely case of reserved suffix clash.
            seen = set()
            for i, lit in enumerate(lits):
                while lit in seen:
                    lit += "_X"
                seen.add(lit)
                lits[i] = lit
            L.append(f"   type {disc_type} is (" + ", ".join(lits) + ");")
            r.disc_type = disc_type
            r.disc_literals = lits
            self.type_names.add(disc_type)
            self.enum_literals.update(lits)
        if union_records:
            L.append("")

        # Record incomplete declarations.
        L.append("   --  Forward declarations for records and opaque handles.")
        for r in self.records.values():
            L.append(f"   type {r.name};")
        L.append("")
        L.append("   --  Opaque C structs/unions.")
        for r in self.records.values():
            if r.opaque:
                L.append(f"   type {r.name} is limited null record;")
                L.append(f"   pragma Convention (C, {r.name});")
        L.append("")

        # Access types for records.
        L.append("   --  Access types for records and opaque handles.")
        for r in self.records.values():
            L.append(f"   type {r.name}_Access is access all {r.name};")
            L.append(f"   pragma Convention (C, {r.name}_Access);")
        L.append("")

        # Pointer typedef aliases (e.g. SDL_GLContext).
        if self.pointer_aliases:
            L.append("   --  Pointer typedefs.")
            for name, info in self.pointer_aliases.items():
                L.append(f"   type {name} is access all {info['target']};")
                L.append(f"   pragma Convention (C, {name});")
            L.append("")

        # Extra access types whose base is available now (not callbacks/late).
        def emit_extra_access(filter_fn, comment):
            any_emitted = False
            for base in sorted(self.extra_access_types):
                if base in self.records or base in self.callbacks or base in self.late_aliases:
                    continue
                if not filter_fn(base):
                    continue
                if not any_emitted:
                    L.append(comment)
                    any_emitted = True
                nm = self.extra_access_types[base]
                L.append(f"   type {nm} is access all {base};")
                L.append(f"   pragma Convention (C, {nm});")
            if any_emitted:
                L.append("")

        emit_extra_access(lambda b: True, "   --  Named access types for scalar/enum/typedef pointers.")

        # Callback types, topologically sorted by callback dependencies.
        self.emit_callbacks(L)

        # Access types whose base is a callback type (e.g. pointer to callback).
        emit_extra_access(lambda b: b in self.callbacks, "   --  Access types to callback variables.")

        # Arrays and complete records/unions in dependency order.
        self.emit_composites(L)

        # Late aliases (typedef of a record) and their access types.
        if self.late_aliases:
            L.append("   --  Late typedef aliases for records.")
            for name, info in self.late_aliases.items():
                L.append(f"   subtype {name} is {info['target']};")
            L.append("")
        late_need = []
        for base in sorted(self.extra_access_types):
            if base in self.late_aliases:
                late_need.append(base)
        if late_need:
            L.append("   --  Access types for late typedef aliases.")
            for base in late_need:
                nm = self.extra_access_types[base]
                L.append(f"   type {nm} is access all {base};")
                L.append(f"   pragma Convention (C, {nm});")
            L.append("")

        # Constants from C macros.
        self.emit_constants(L)
        L.append("end Adasdl3;")
        (self.out / "adasdl3.ads").write_text("\n".join(L) + "\n")

    def emit_callbacks(self, L):
        if not self.callbacks:
            return
        # Dependency order: callback A depends on callback B if B appears in
        # A's parameter/return types.
        deps = {name: set() for name in self.callbacks}
        for name, cb in self.callbacks.items():
            raw = cb.ret + " " + " ".join(cb.params)
            for other in self.callbacks:
                if other != name and re.search(rf"\b{re.escape(other)}\b", raw):
                    # Ignore self-return in pointer? not present
                    deps[name].add(other)
        order = []
        state = {}

        def visit(nm):
            st = state.get(nm, 0)
            if st == 2:
                return
            if st == 1:
                # cycle shouldn't happen; break it
                return
            state[nm] = 1
            for d in sorted(deps[nm]):
                visit(d)
            state[nm] = 2
            order.append(nm)

        for nm in self.callbacks:
            visit(nm)

        L.append("   --  C callback types.")
        for name in order:
            cb = self.callbacks[name]
            keyword = "procedure" if cb.ada_ret is None else "function"
            params = cb.ada_params or []
            L.append(f"   type {name} is access {keyword}")
            if params:
                line = "     ("
                for i, (pn, pt) in enumerate(params):
                    piece = f"{pn} : {pt}" + (";" if i < len(params) - 1 else ")")
                    if len(line) + len(piece) + 1 > 100:
                        L.append(line)
                        line = "      " + piece
                    else:
                        line += (" " if line != "     (" else "") + piece
                if line.strip():
                    L.append(line)
            if cb.ada_ret is not None:
                if params:
                    L.append(f"     return {cb.ada_ret}")
                else:
                    L.append(f"     return {cb.ada_ret}")
            # remove trailing semicolon from last parameter? Syntax:
            # type T is access function (A : X; B : Y) return R;
            # We joined last param with ")" no semicolon.
            # Append aspect on the same logical declaration:
            # Rewrite last line to include " with Convention => C;".
            if params:
                # Last line is either "     ...)" or "     ... ;"? It ends with ')'.
                L[-1] = L[-1] + " with Convention => C;"
            else:
                if cb.ada_ret is not None:
                    L[-1] = L[-1] + " with Convention => C;"
                else:
                    L[-1] = L[-1] + " with Convention => C;"
        L.append("")

    def emit_composites(self, L):
        # Build nodes for complete records and arrays.
        nodes = []
        for r in self.records.values():
            if r.complete:
                nodes.append(("rec", r.name))
        for key, info in self.array_types.items():
            nodes.append(("arr", info["name"]))
        info_by_name = {info["name"]: info for info in self.array_types.values()}
        rec_by_name = {r.name: r for r in self.records.values() if r.complete}
        deps = {n: set() for n in nodes}

        def value_dep_from_ada(ada):
            if ada in rec_by_name:
                return ("rec", ada)
            if ada in info_by_name:
                return ("arr", ada)
            return None

        for kind, name in nodes:
            if kind == "rec":
                r = rec_by_name[name]
                for _, ftype, _ in r.fields:
                    d = value_dep_from_ada(ftype)
                    if d:
                        deps[(kind, name)].add(d)
            else:
                info = info_by_name[name]
                d = value_dep_from_ada(info["elem"])
                if d and d[0] == "rec":
                    deps[(kind, name)].add(d)
        order = []
        state = {}

        def visit(node):
            st = state.get(node, 0)
            if st == 2:
                return
            if st == 1:
                raise ValueError(f"cyclic value dependency involving {node}")
            state[node] = 1
            for d in deps.get(node, ()):
                visit(d)
            state[node] = 2
            order.append(node)

        # Preserve declaration order where possible (reverse sorted? nodes
        # already in model order; DFS visits dependencies first).
        for node in nodes:
            visit(node)

        L.append("   --  Structs, unions and fixed-size array field helpers.")
        for kind, name in order:
            if kind == "arr":
                info = info_by_name[name]
                dims = info["dims"]
                if len(dims) == 1:
                    rng = f"0 .. {dims[0] - 1}"
                else:
                    rng = ", ".join(f"0 .. {d - 1}" for d in dims)
                L.append(f"   type {name} is array ({rng}) of {info['elem']};")
                L.append(f"   pragma Convention (C, {name});")
                L.append("")
                continue
            r = rec_by_name[name]
            if not r.is_union:
                L.append(f"   type {r.name} is record")
                if not r.fields:
                    L.append("      null;")
                for fname, ftype, _ in r.fields:
                    L.append(f"      {fname} : {ftype};")
                L.append("   end record;")
                L.append(f"   pragma Convention (C, {r.name});")
                if r.size is not None:
                    L.append(f"   for {r.name}'Size use {r.size * 8};")
                if r.align is not None:
                    L.append(f"   for {r.name}'Alignment use {r.align};")
                L.append("")
            else:
                # Unchecked_Union variant record; discriminant overlays the
                # union storage and has no runtime storage.
                disc = r.disc_type
                lits = r.disc_literals
                default = lits[-1] if lits else "others"
                L.append(f"   type {r.name} (Kind : {disc} := {default}) is record")
                L.append("      case Kind is")
                for (fname, ftype, _), lit in zip(r.fields, lits):
                    L.append(f"         when {lit} => {fname} : {ftype};")
                L.append("      end case;")
                L.append("   end record;")
                L.append(f"   pragma Unchecked_Union ({r.name});")
                L.append(f"   pragma Convention (C, {r.name});")
                if r.size is not None:
                    L.append(f"   for {r.name}'Size use {r.size * 8};")
                if r.align is not None:
                    L.append(f"   for {r.name}'Alignment use {r.align};")
                L.append("")

    def emit_constants(self, L):
        if self.special_int_constants:
            L.append("   --  SDL_EventType values (SDL_EventType is a Uint32 subtype).")
            for nm, v in self.special_int_constants:
                L.append(f"   {nm} : constant := {v};")
            L.append("")
        if not self.macro_constants:
            return
        L.append("   --  Public C constants (from SDL3 headers).")
        # Enum literals and type names share the root namespace.
        occupied = set(self.enum_literals) | set(self.type_names)
        # Also avoid synthetic discriminator literals and existing decl names.
        seen_macro = set()
        for name, kind, value, h in sorted(self.macro_constants):
            if name in occupied or name in seen_macro:
                continue
            seen_macro.add(name)
            if kind == "string":
                s = value.replace('"', '""')
                # Embed control characters as Character'Val concatenation.
                if any(ord(ch) < 32 or ord(ch) > 126 for ch in s):
                    parts = []
                    cur = []
                    for ch in s:
                        if 32 <= ord(ch) <= 126:
                            cur.append(ch)
                        else:
                            if cur:
                                parts.append('"' + "".join(cur) + '"')
                                cur = []
                            parts.append(f"Character'Val ({ord(ch)})")
                    if cur:
                        parts.append('"' + "".join(cur) + '"')
                    expr = " & ".join(parts)
                else:
                    expr = f'"{s}"'
                L.append(f"   {name} : constant String := {expr};")
            elif kind == "int":
                v = str(value)
                if v.startswith("-"):
                    L.append(f"   {name} : constant := {v};")
                else:
                    L.append(f"   {name} : constant := {v};")
            elif kind == "float":
                v = value
                if "e" not in v.lower() and "." not in v:
                    v += ".0"
                L.append(f"   {name} : constant := {v};")
        L.append("")
        L.append("   --  Version constants (also available via Adasdl3.Version).")
        L.append("")

    def emit_packages(self):
        by_pkg = collections.defaultdict(list)
        pkg_header = {}
        for f in self.functions:
            by_pkg[f["pkg"]].append(f)
            pkg_header.setdefault(f["pkg"], f["header"])
        manual_pkgs = set(MANUAL_SPEC_EXTRAS)
        for pkg in sorted(set(by_pkg) | manual_pkgs):
            fname = "adasdl3-" + pkg.lower() + ".ads"
            L = [
                "--  AdaSdl3 - Ada 2012 binding to SDL3",
                "--  Generated by tools/generate_bindings.py.  Do not edit by hand.",
                "",
                f"package Adasdl3.{pkg} is",
                "",
            ]
            for f in by_pkg.get(pkg, []):
                params = f["params"]
                ret = f["ret"]
                if ret is None:
                    L.append(f"   procedure {f['name']}")
                else:
                    L.append(f"   function {f['name']}")
                if params:
                    line = "     ("
                    for i, (pn, pt) in enumerate(params):
                        piece = f"{pn} : {pt}" + (";" if i < len(params) - 1 else ")")
                        if len(line) + len(piece) + 1 > 100:
                            L.append(line)
                            line = "      " + piece
                        else:
                            line += (" " if line != "     (" else "") + piece
                    if line.strip():
                        L.append(line)
                if ret is not None:
                    L.append(f"     return {ret}")
                # Add import aspect to the final declaration line.  For
                # procedures with parameters that line ends with ')', for
                # parameterless procedures it is the procedure line itself,
                # and for functions it is the return line; all accept an
                # aspect directly before the terminating semicolon.
                L[-1] = (
                    L[-1]
                    + f' with Import => True, Convention => C, External_Name => "{f["name"]}";'
                )
            if pkg in MANUAL_SPEC_EXTRAS:
                L.append(MANUAL_SPEC_EXTRAS[pkg].rstrip())
            L.append("")
            L.append(f"end Adasdl3.{pkg};")
            (self.out / fname).write_text("\n".join(L) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sdl-root", type=Path, default=DEFAULT_ROOT)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--keep-temp", action="store_true")
    args = ap.parse_args()
    g = Generator(args.sdl_root, args.out, args.keep_temp)
    try:
        g.build_model()
        g.emit()
        print(
            f"Generated {len(g.records)} record/opaque types, "
            f"{len(g.enums)} enums, {len(g.callbacks)} callbacks, "
            f"{len(g.functions)} imported functions, "
            f"{len(g.macro_constants)} macro constants."
        )
        print(
            f"Skipped inline: {len(g.inline_functions)}, "
            f"variadic/va_list: {len(g.variadic_functions)}, "
            f"other: {len(g.skipped_functions)}"
        )
    finally:
        if not args.keep_temp:
            shutil.rmtree(g.tmpdir, ignore_errors=True)


if __name__ == "__main__":
    main()
