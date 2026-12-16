# AdaSdl3

`AdaSdl3` is an Ada 2012 (GNAT) binding library for **SDL 3.4.4**.

It is a thin, ABI-faithful binding: C types, structs, callbacks, constants and
exported functions keep their SDL names (for example `SDL_Window`,
`SDL_CreateWindow`, `SDL_EVENT_QUIT`, `SDL_WINDOW_FULLSCREEN`), organized into
child packages such as `Adasdl3.Video`, `Adasdl3.Render`, `Adasdl3.Events`,
`Adasdl3.Audio`, and `Adasdl3.GPU`.

## Coverage

Generated from the public SDL3 headers of this source tree (version 3.4.4,
64-bit Linux/x86-64 configuration):

| Item | Count / status |
| --- | --- |
| Exported non-variadic functions imported directly | 1221 |
| Header-only inline functions implemented in Ada | 15 (rect, bits, endian, overflow helpers) |
| Public C enums exposed | 94 Ada enums + `SDL_EventType` as a `Uint32` subtype |
| Callback types | 60 (35 typedefs + 25 synthesized inline-field callbacks) |
| Public records / unions / opaque handles | 173 (121 named complete structs/unions + 5 synthesized nested records + 47 opaque handles) |
| Object-like macro constants (integer, float, String) | 772 |
| Variadic / `va_list` formatting functions | skipped, except `SDL_SetError` / logging string wrappers |
| Child packages (plus root `Adasdl3` and helper `Adasdl3.Arrays`) | 53 + root |

The C ABI layout of all 121 named complete public structs/unions plus the 5
synthesized nested records (size, alignment, and 958 entries total) were checked
against clang's layout dump; the included layout and callback tests exercise
representative layouts and calling conventions at run time.

## Requirements

* GNAT with Ada 2012 support (`gnatmake`/`gprbuild`; tested with GNAT 13.3)
* SDL3 shared library and development headers (`libSDL3`, this tree's
  `build/libSDL3.so` or an installed `/usr/local/lib/libSDL3.so`)
* Python 3 and `clang` only if you want to regenerate the bindings

## Building the library

```sh
cd AdaSdl3
gprbuild -P adasdl3.gpr
```

This produces `AdaSdl3/lib/libadasdl3.a` (the default is a static library).
A shared library can be built with:

```sh
gprbuild -P adasdl3.gpr -XADASDL3_LIBRARY_KIND=dynamic
```

The project exports `-lSDL3` via `Linker_Options`, so programs that `with`
`adasdl3.gpr` link against SDL3 automatically. If SDL3 is installed in a
non-standard directory, pass `-largs -L/path/to/lib` to `gprbuild` when linking
an executable (or set `LIBRARY_PATH`).

The C support shim (`src/c/adasdl3_support.c`) only wraps the variadic
`SDL_SetError` / `SDL_LogMessage` entry points with fixed-string calls so they
can be called from Ada.

## Using the binding

Add the project to your GPR project:

```ada
with "/path/to/AdaSdl3/adasdl3.gpr";
project My_App is
   for Source_Dirs use ("src");
   for Object_Dir use "obj";
   for Main use ("main.adb");
end My_App;
```

A minimal program:

```ada
with Ada.Text_IO;
with Interfaces.C.Strings;

with Adasdl3;
with Adasdl3.Error;
with Adasdl3.Init;
with Adasdl3.Video;
with Adasdl3.Events;

procedure Main is
   use type Adasdl3.SDL_InitFlags;
   use type Adasdl3.SDL_WindowFlags;
   use type Adasdl3.SDL_Window_Access;
   use type Adasdl3.Uint32;

   Title : Adasdl3.C_String := Interfaces.C.Strings.New_String ("Hello SDL3");
   Window : Adasdl3.SDL_Window_Access;
   Event : aliased Adasdl3.SDL_Event;
begin
   if not Adasdl3.Init.SDL_Init
     (Adasdl3.SDL_INIT_VIDEO or Adasdl3.SDL_INIT_EVENTS)
   then
      raise Program_Error with
        Interfaces.C.Strings.Value (Adasdl3.Error.SDL_GetError);
   end if;

   Window := Adasdl3.Video.SDL_CreateWindow
     (Title, 640, 480, Adasdl3.SDL_WINDOW_RESIZABLE);
   if Window = null then
      raise Program_Error with
        Interfaces.C.Strings.Value (Adasdl3.Error.SDL_GetError);
   end if;

   while Adasdl3.Events.SDL_PollEvent (Event'Access) loop
      if Event.type_v = Adasdl3.SDL_EVENT_QUIT then
         exit;
      end if;
   end loop;

   Adasdl3.Video.SDL_DestroyWindow (Window);
   Adasdl3.Init.SDL_Quit;
   Interfaces.C.Strings.Free (Title);
end Main;
```

The complete runnable smoke program is in `examples/smoke/smoke.adb`; it also
shows renderer, event, error/log wrapper, array pointer and macro-helper usage.

### Important Ada usage notes

* Constants like `SDL_INIT_VIDEO`, `SDL_WINDOW_RESIZABLE` and `SDL_EVENT_QUIT`
  are universal named numbers, so they adapt to the expected integer/subtype
  context. For operators (`=`, `or`, etc.) on scalar/access types, bring the
  operators into scope with `use type Adasdl3.SDL_WindowFlags;`,
  `use type Adasdl3.Uint32;`, etc. Enum operators are directly visible with
  `use Adasdl3;`.
* `Bool` is a subtype of `Standard.Boolean`; functions returning `Bool` can be
  used directly in `if`, `while`, `and then`, `not`, and logical expressions.
  When compiling with `-gnatwa`, GNAT emits its informational 8-bit Boolean
  warning for imported C `bool` parameters; the library project uses
  `-gnatwX` to suppress it, and consumer projects can do the same.
* `C_String` is a subtype of `Interfaces.C.Strings.chars_ptr`. Use
  `Interfaces.C.Strings.New_String`, `.Value`, and `.Free` for conversions.
* Fields/functions named after Ada reserved words get a `_v` suffix:
  `type_v`, `constant_v`, `mod_v`, `function_v`, `delay_v`, `end_v`, `rem_v`.
* `SDL_EventType` is deliberately a subtype of `Uint32` with integer constants
  (`SDL_EVENT_*`), because SDL3 event APIs and `SDL_Event.type` use `Uint32`
  and allow user-defined event numbers. This makes `Event.type_v =
  SDL_EVENT_QUIT` and `SDL_HasEvent (SDL_EVENT_QUIT)` work without conversion.
* Other C enums are Ada enumeration types with representation clauses.
  Duplicate C enum values (endianness aliases such as `SDL_PIXELFORMAT_RGBA32`
  or `SDL_AUDIO_S16`, and `*_FIRST`/`*_LAST` aliases) are exposed as typed
  constants of the enumeration type, because Ada does not permit duplicate
  enumeration representation values.
* C unions (`SDL_Event`, `SDL_HapticEffect`, and the nested unions in
  `SDL_GamepadBinding`) are `Unchecked_Union` variant records. The synthetic
  discriminant (`*_Field` enum) has no run-time storage; members overlay at
  offset 0 and are all accessible, just like a C union. The default
  discriminant is the last member (for `SDL_Event` that is the 128-byte
  `padding` member, so `SDL_Event` is always 128 bytes).
* C callbacks are access-to-subprogram types with `Convention => C`. Any Ada
  subprogram you pass as a callback must be declared with
  `with Convention => C`:

  ```ada
  function My_Timer
    (userdata : Adasdl3.Void_Pointer;
     timerID  : Adasdl3.SDL_TimerID;
     interval : Adasdl3.Uint32) return Adasdl3.Uint32
    with Convention => C;
  ```

  See `tests/callbacks/` for timer, thread, and event-filter callback tests.
* C pointers:
  * `T *` parameters become anonymous `access [constant] T` parameters, so
    local `aliased` objects can be passed with `'Access`, and returned named
    access values can be passed directly.
  * `T *` return values and record fields use named `T_Access` types
    (`access all T`), with `Convention => C`. For an opaque handle, hold the
    returned value in a variable of that `_Access` type. `const` on pointer
    targets is only preserved for parameters; fields/returns use mutable
    access types.
  * `void *` / `const void *` map to `Void_Pointer` (`System.Address`).
    `char *` / `const char *` map to `C_String`.
  * `char **`, `void **`, and multi-level pointer types (`T **`) map to
    `Void_Pointer` (raw `System.Address`). For single-level pointers to arrays
    returned together with a count (for example `SDL_GetDisplays`), instantiate
    `Adasdl3.Arrays`:

    ```ada
    package Display_Pointers is new Adasdl3.Arrays
      (Adasdl3.SDL_DisplayID, Adasdl3.SDL_DisplayID_Access);
    Count : aliased Adasdl3.C_Int;
    P : Adasdl3.SDL_DisplayID_Access := Adasdl3.Video.SDL_GetDisplays (Count'Access);
    First : Adasdl3.SDL_DisplayID := Display_Pointers.Get (P, 0);
    Adasdl3.Stdinc.SDL_free (Display_Pointers.As_Void_Pointer (P));
    ```
* Record sizes/alignments are emitted explicitly from clang's layout dump.
  GNAT's `Convention => C` gives matching field offsets, and the explicit
  `'Size`/`'Alignment` clauses include C tail padding.

## Package overview

All C types, enums, callback types and constants are declared in the root
package `Adasdl3`. Exported functions live in child packages named after their
SDL header:

| SDL header | Ada package |
| --- | --- |
| `SDL.h` shared types/constants | `Adasdl3` |
| `SDL_init.h`, `SDL_error.h`, `SDL_version.h` | `Adasdl3.Init`, `.Error`, `.Version` |
| `SDL_video.h`, `SDL_render.h`, `SDL_surface.h`, `SDL_pixels.h` | `Adasdl3.Video`, `.Render`, `.Surface`, `.Pixels` |
| `SDL_events.h`, `SDL_keyboard.h`, `SDL_mouse.h`, `SDL_touch.h`, `SDL_pen.h` | `Adasdl3.Events`, `.Keyboard`, `.Mouse`, `.Touch`, `.Pen` |
| `SDL_audio.h`, `SDL_joystick.h`, `SDL_gamepad.h`, `SDL_haptic.h` | `Adasdl3.Audio`, `.Joystick`, `.Gamepad`, `.Haptic` |
| `SDL_thread.h`, `SDL_mutex.h`, `SDL_atomic.h`, `SDL_timer.h` | `Adasdl3.Thread`, `.Mutex`, `.Atomic`, `.Timer` |
| `SDL_filesystem.h`, `SDL_iostream.h`, `SDL_storage.h`, `SDL_asyncio.h`, `SDL_process.h` | `Adasdl3.Filesystem`, `.IO_Stream`, `.Storage`, `.Async_IO`, `.Process` |
| `SDL_gpu.h`, `SDL_vulkan.h`, `SDL_metal.h` | `Adasdl3.GPU`, `.Vulkan`, `.Metal` |
| `SDL_stdinc.h`, `SDL_rect.h`, `SDL_bits.h`, `SDL_endian.h` | `Adasdl3.Stdinc`, `.Rect`, `.Bits`, `.Endian` |
| `SDL_hints.h`, `SDL_properties.h`, `SDL_system.h`, `SDL_platform.h` | `Adasdl3.Hints`, `.Properties`, `.Platform` |
| Others (`dialog`, `clipboard`, `camera`, `tray`, `messagebox`, `log`, `locale`, `loadso`, `misc`, `power`, `cpuinfo`, `guid`, `hidapi`, `time`, `sensor`, `assert`, `main`) | Corresponding `Adasdl3.*` child package |

`Adasdl3.Arrays` is a hand-written generic helper for pointer-to-array results;
it has no SDL header counterpart.

## Tests and examples

```sh
# Basic end-to-end test (headless dummy video driver)
cd AdaSdl3/examples/smoke
gprbuild -P smoke.gpr
SDL_VIDEODRIVER=dummy ./smoke

# Timer / thread / event-filter callback ABI tests
cd ../../tests/callbacks
gprbuild -P test_callbacks.gpr
SDL_VIDEODRIVER=dummy ./test_callbacks

# Struct/union layout and macro helper tests
cd ../layout
gprbuild -P test_layout.gpr
./test_layout
```

All three tests pass on the 64-bit Linux build in this tree.

## Regenerating

The generated `.ads` and manual bodies are checked in. To regenerate the
binding from the SDL headers (for example after updating SDL3 or targeting a
different ABI):

```sh
python3 AdaSdl3/tools/generate_bindings.py
```

The generator uses clang's JSON AST dump, macro dump, and complete record
layout dump, and writes the `.ads` files under `AdaSdl3/src`. Hand-written
bodies/helpers under `AdaSdl3/src/manual` and `AdaSdl3/src/c` are not
overwritten. Build the SDL3 headers/configuration first (the generator includes
`include/`, `build/include-config-relwithdebinfo/`, and
`build/include-revision/`).

## Known limitations

* **Variadic functions:** Ada has no C variadic call syntax. `SDL_SetError` and
  the `SDL_Log*` family are available through fixed-string Ada wrappers in
  `Adasdl3.Error` / `Adasdl3.Log`; the other variadic/`va_list` formatting
  entry points (`SDL_snprintf`, `SDL_sscanf`, `SDL_asprintf`, `SDL_swprintf`,
  `SDL_IOprintf`, `SDL_RenderDebugTextFormat`, etc.) are not imported. Use Ada
  formatting/string packages to build the string, then call the non-variadic
  API (for example `SDL_RenderDebugText`, or the `SDL_Log` wrapper).
* **Platform-specific APIs:** declarations that only exist when compiling for
  Windows, Android, iOS, GDK, Xbox, or with an external Vulkan/OpenGL header
  configuration are not generated by the default Linux run (for example
  `SDL_SetWindowsMessageHook`, Android JNI helpers, GDK queue functions).
  Core SDL3 APIs across video, render, audio, input, events, threads, storage,
  filesystem, GPU, Vulkan setup, etc. are covered.
* **Old names:** `SDL_oldnames.h` compatibility macros and the old 2D
  `SDL_*` libc aliases are not exposed.
* **`SDL_main`:** not imported; on Unix `SDLCALL SDL_main` is a header macro
  entry point, not a library symbol.
* **Target ABI:** the checked-in layout clauses were generated for 64-bit
  Linux/x86-64. On a different pointer size/platform, regenerate with the
  generator using that platform's SDL headers so `'Size`/`'Alignment` clauses
  match the target C ABI.
* **Not a high-level framework:** this is a thin binding. It intentionally
  keeps SDL names, pointer-based APIs, unchecked unions, and explicit
  `use type` requirements rather than wrapping SDL in an idiomatic
  object-oriented Ada API.
* **Name shadowing:** the macro helper `SDL_PIXELTYPE` has the same
  case-insensitive Ada name as the type `SDL_PixelType`; call the helper
  qualified (`Adasdl3.Pixels.SDL_PIXELTYPE (Format)`) if both are in scope.

The binding is provided under the same zlib-style terms as SDL3; see the
`LICENSE.txt` in the SDL3 root directory.
