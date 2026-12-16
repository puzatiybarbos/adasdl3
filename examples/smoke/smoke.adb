with Ada.Text_IO;
with Ada.Unchecked_Conversion;
with Interfaces.C.Strings;
with System;

with Adasdl3;
with Adasdl3.Arrays;
with Adasdl3.Atomic;
with Adasdl3.Audio;
with Adasdl3.Bits;
with Adasdl3.Endian;
with Adasdl3.Error;
with Adasdl3.Events;
with Adasdl3.Init;
with Adasdl3.Keyboard;
with Adasdl3.Log;
with Adasdl3.Mouse;
with Adasdl3.Pixels;
with Adasdl3.Rects;
with Adasdl3.Render;
with Adasdl3.Stdinc;
with Adasdl3.Timer;
with Adasdl3.Version_Info;
with Adasdl3.Video;

procedure Smoke is
   use Ada.Text_IO;
   use type Adasdl3.Bool;
   use type Adasdl3.C_Int;
   use type Adasdl3.C_Float;
   use type Adasdl3.C_Size_T;
   use type Adasdl3.AudioFormat;
   use type Adasdl3.ColorRange;
   use type Adasdl3.InitFlags;
   use type Adasdl3.Keycode;
   use type Adasdl3.PixelType;
   use type Adasdl3.Scancode;
   use type Adasdl3.AtomicInt;
   use type Adasdl3.LogPriority;
   use type Adasdl3.Sint32;
   use type Adasdl3.Uint32;
   use type Adasdl3.Uint64;
   use type Adasdl3.WindowFlags;
   use type Adasdl3.Window_Access;
   use type Adasdl3.Renderer_Access;
   use type Adasdl3.DisplayID_Access;

   package Display_Pointers is new Adasdl3.Arrays
     (Adasdl3.DisplayID, Adasdl3.DisplayID_Access);

   function To_String (S : Adasdl3.C_String) return String
     renames Interfaces.C.Strings.Value;

   Title : constant String := "AdaSdl3 smoke test";
   Title_C : Adasdl3.C_String := Interfaces.C.Strings.New_String (Title);
   Window : Adasdl3.Window_Access;
   W, H : aliased Adasdl3.C_Int;
   R : aliased Adasdl3.Rect := (x => 0, y => 0, w => 10, h => 10);
   R2 : aliased Adasdl3.Rect := (x => 0, y => 0, w => 10, h => 10);
   FR : aliased Adasdl3.FRect;
   P : aliased Adasdl3.Point := (x => 5, y => 5);
   E : aliased Adasdl3.Event;
   T0, T1 : Adasdl3.Uint64;
   Got_User : Boolean := False;
   Size_Out : aliased Adasdl3.C_Size_T;
   Display_Count : aliased Adasdl3.C_Int;
   Displays : Adasdl3.DisplayID_Access;
   First_Display : Adasdl3.DisplayID;
   Renderer : Adasdl3.Renderer_Access;
   F : constant Adasdl3.C_Float := 1.5;
   F_Back : Adasdl3.C_Float;

   procedure Check (Condition : Boolean; Message : String) is
   begin
      if not Condition then
         Put_Line ("FAIL: " & Message);
         raise Program_Error;
      end if;
   end Check;

   procedure Check (Condition : Adasdl3.Bool; Message : String) is
   begin
      Check (Boolean (Condition), Message);
   end Check;
begin
   Put_Line ("SDL version number:" & Adasdl3.C_Int'Image (Adasdl3.Version_Info.GetVersion));
   Check (Adasdl3.Version_Info.GetVersion = 3004004, "version number");
   Put_Line ("Revision: " & To_String (Adasdl3.Version_Info.GetRevision));

   --  Error/string wrapper around variadic SetError.
   Check (not Adasdl3.Error.SetError ("adasdl3 error test"), "SetError");
   Check (To_String (Adasdl3.Error.GetError) = "adasdl3 error test", "GetError");
   Check (Adasdl3.Error.ClearError, "ClearError");
   Check (not Adasdl3.Error.SetError ("second message"), "SetError 2");
   Check (To_String (Adasdl3.Error.GetError) = "second message", "GetError 2");

   Adasdl3.Log.Log ("AdaSdl3: log wrapper works");

   --  Inline helpers.
   Adasdl3.Rects.RectToFRect (R'Access, FR'Access);
   Check (FR.w = 10.0, "RectToFRect");
   Check (not Adasdl3.Rects.RectEmpty (R'Access), "RectEmpty");
   Check (Adasdl3.Rects.PointInRect (P'Access, R'Access), "PointInRect");
   Check (Adasdl3.Rects.RectsEqual (R'Access, R2'Access), "RectsEqual");
   Check (Adasdl3.Bits.MostSignificantBitIndex32 (8) = 3, "MSB index");
   Check (Adasdl3.Bits.HasExactlyOneBitSet32 (16), "one bit");
   Check (not Adasdl3.Bits.HasExactlyOneBitSet32 (17), "two bits");
   F_Back := Adasdl3.Endian.SwapFloat (F);
   Check (F_Back /= F, "SwapFloat changes value");
   Check (Adasdl3.Endian.SwapFloat (F_Back) = F, "SwapFloat involution");
   Check (Adasdl3.Stdinc.size_mul_check_overflow (6, 7, Size_Out'Access), "mul overflow");
   Check (Size_Out = 42, "mul result");
   Check (not Adasdl3.Stdinc.size_mul_check_overflow (Adasdl3.C_Size_T'Last, 2, Size_Out'Access),
          "mul overflow detection");
   Check (Adasdl3.Stdinc.FOURCC (65, 66, 67, 68) = 16#4443_4241#, "FOURCC");

   --  Macro helpers.
   Check (Adasdl3.Timer.MS_TO_NS (10) = 10_000_000, "MS_TO_NS");
   Check (Adasdl3.Timer.NS_TO_MS (10_000_000) = 10, "NS_TO_MS");
   Check (Adasdl3.Version_Info.VERSIONNUM (3, 4, 4) = 3_004_004, "VERSIONNUM");
   Check (Adasdl3.Version_Info.VERSION_ATLEAST (3, 2, 0), "VERSION_ATLEAST");
   Check (Adasdl3.Video.WINDOWPOS_ISUNDEFINED
            (Adasdl3.Video.WINDOWPOS_UNDEFINED_DISPLAY (2)),
          "WINDOWPOS undefined");
   Check (Adasdl3.Video.WINDOWPOS_ISCENTERED
            (Adasdl3.Video.WINDOWPOS_CENTERED_DISPLAY (1)),
          "WINDOWPOS centered");
   Check (Adasdl3.Mouse.BUTTON_MASK (Adasdl3.BUTTON_RIGHT) = 4, "BUTTON_MASK");
   Check (Adasdl3.Keyboard.SCANCODE_TO_KEYCODE (Adasdl3.SCANCODE_A) =
            Adasdl3.Keycode (16#4000_0004#), "SCANCODE_TO_KEYCODE");
   Check (Adasdl3.Pixels.PIXELTYPE (Adasdl3.PIXELFORMAT_ABGR8888) =
            Adasdl3.PIXELTYPE_PACKED32, "PIXELTYPE");
   Check (Adasdl3.Pixels.BITSPERPIXEL (Adasdl3.PIXELFORMAT_ABGR8888) = 32,
          "BITSPERPIXEL");
   Check (Adasdl3.Pixels.BYTESPERPIXEL (Adasdl3.PIXELFORMAT_ABGR8888) = 4,
          "BYTESPERPIXEL");
   Check (Adasdl3.Pixels.ISPIXELFORMAT_PACKED (Adasdl3.PIXELFORMAT_ABGR8888),
          "ISPIXELFORMAT_PACKED");
   Check (Adasdl3.Pixels.ISPIXELFORMAT_ALPHA (Adasdl3.PIXELFORMAT_ABGR8888),
          "ISPIXELFORMAT_ALPHA");
   Check (Adasdl3.Pixels.COLORSPACERANGE (Adasdl3.COLORSPACE_SRGB) =
            Adasdl3.COLOR_RANGE_FULL, "COLORSPACERANGE");
   Check (Adasdl3.Audio.AUDIO_BITSIZE (Adasdl3.AUDIO_S16LE) = 16, "AUDIO_BITSIZE");
   Check (Adasdl3.Audio.AUDIO_BYTESIZE (Adasdl3.AUDIO_S16LE) = 2, "AUDIO_BYTESIZE");
   Check (Adasdl3.Audio.AUDIO_ISSIGNED (Adasdl3.AUDIO_S16LE), "AUDIO_ISSIGNED");
   Check (not Adasdl3.Audio.AUDIO_ISFLOAT (Adasdl3.AUDIO_S16LE), "AUDIO_ISFLOAT");
   declare
      Ref : aliased Adasdl3.AtomicInt := (value => 1);
   begin
      Check (Adasdl3.Atomic.AtomicIncRef (Ref'Access) = 1, "AtomicIncRef previous");
      Check (Ref.value = 2, "AtomicIncRef value");
      Check (not Adasdl3.Atomic.AtomicDecRef (Ref'Access), "AtomicDecRef");
      Check (Ref.value = 1, "Atomic value");
   end;

   --  SDL initialization, timer, window, events.
   Check (Adasdl3.Init.Init (Adasdl3.INIT_VIDEO or Adasdl3.INIT_EVENTS), "Init");
   T0 := Adasdl3.Timer.GetTicks;
   Adasdl3.Timer.Delay_v (5);
   T1 := Adasdl3.Timer.GetTicks;
   Check (T1 >= T0 + 5, "Delay");

   Window := Adasdl3.Video.CreateWindow
     (Title_C, 320, 240, Adasdl3.WINDOW_HIDDEN);
   Check (Window /= null, "CreateWindow");
   Check (Adasdl3.Video.GetWindowSize (Window, W'Access, H'Access), "GetWindowSize");
   Check (W = 320 and then H = 240, "window size values");

   Displays := Adasdl3.Video.GetDisplays (Display_Count'Access);
   Check (Displays /= null and then Display_Count >= 1, "GetDisplays");
   First_Display := Display_Pointers.Get (Displays, 0);
   Check (First_Display /= 0, "first display id");
   Adasdl3.Stdinc.free (Display_Pointers.As_Void_Pointer (Displays));

   Renderer := Adasdl3.Render.CreateRenderer
     (Window, Interfaces.C.Strings.Null_Ptr);
   Check (Renderer /= null, "CreateRenderer");
   Check (Adasdl3.Render.SetRenderDrawColor (Renderer, 255, 0, 0, 255),
          "SetRenderDrawColor");
   Check (Adasdl3.Render.RenderClear (Renderer), "RenderClear");
   Check (Adasdl3.Render.RenderFillRect (Renderer, FR'Access), "RenderFillRect");
   Check (Adasdl3.Render.RenderPresent (Renderer), "RenderPresent");
   Adasdl3.Render.DestroyRenderer (Renderer);

   --  Build a user event using the unchecked union fields.
   E.user.type_v := Adasdl3.EVENT_USER;
   E.user.reserved := 0;
   E.user.timestamp := 0;
   E.user.windowID := 0;
   E.user.code := 12345;
   E.user.data1 := System.Null_Address;
   E.user.data2 := System.Null_Address;
   Check (Adasdl3.Events.PushEvent (E'Access), "PushEvent");

   Adasdl3.Events.PumpEvents;
   while Adasdl3.Events.PollEvent (E'Access) loop
      if E.type_v = Adasdl3.EVENT_USER then
         Check (E.user.code = 12345, "user event code");
         Got_User := True;
      end if;
   end loop;
   Check (Got_User, "received user event");

   Adasdl3.Video.DestroyWindow (Window);
   Adasdl3.Init.Quit;
   Interfaces.C.Strings.Free (Title_C);
   Put_Line ("AdaSdl3 smoke test: PASS");
end Smoke;
