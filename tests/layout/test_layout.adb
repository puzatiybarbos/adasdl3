with Ada.Text_IO;
with System;
with System.Storage_Elements;
with Adasdl3;

procedure Test_Layout is
   use Ada.Text_IO;
   use Adasdl3;
   package SE renames System.Storage_Elements;
   use type SE.Integer_Address;
   use type Uint8;
   use type Uint16;
   use type Uint32;
   use type Uint64;
   use type C_Int;
   use type Keycode;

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

   function Offset (Field, Obj : System.Address) return Integer is
     (Integer (SE.To_Integer (Field) - SE.To_Integer (Obj)));

   Keyboard : aliased KeyboardEvent;
   Event : aliased Adasdl3.Event;
   Binding : aliased GamepadBinding;
   Haptic : aliased HapticEffect;
begin
   --  Sizes and alignments of representative C structs/unions.
   Check (Rect'Size / 8 = 16 and then Rect'Alignment = 4, "Rect layout");
   Check (FRect'Size / 8 = 16 and then FRect'Alignment = 4, "FRect layout");
   Check (AudioSpec'Size / 8 = 12 and then AudioSpec'Alignment = 4,
          "AudioSpec layout");
   Check (Vertex'Size / 8 = 32 and then Vertex'Alignment = 4, "Vertex layout");
   Check (Event'Size / 8 = 128 and then Event'Alignment = 8, "Event layout");
   Check (GamepadBinding'Size / 8 = 32 and then GamepadBinding'Alignment = 4,
          "GamepadBinding layout");
   Check (HapticEffect'Size / 8 = 72 and then HapticEffect'Alignment = 8,
          "HapticEffect layout");
   Check (IOStreamInterface'Size / 8 = 56
            and then IOStreamInterface'Alignment = 8,
          "IOStreamInterface layout");
   Check (StorageInterface'Size / 8 = 96 and then StorageInterface'Alignment = 8,
          "StorageInterface layout");
   Check (Surface'Size / 8 = 48 and then Surface'Alignment = 8,
          "Surface layout");
   Check (MessageBoxData'Size / 8 = 56 and then MessageBoxData'Alignment = 8,
          "MessageBoxData layout");

   --  Field offsets in a public event struct (with tail padding).
   Check (KeyboardEvent'Size / 8 = 40, "KeyboardEvent size");
   Check (Offset (Keyboard.windowID'Address, Keyboard'Address) = 16, "windowID offset");
   Check (Offset (Keyboard.scancode'Address, Keyboard'Address) = 24, "scancode offset");
   Check (Offset (Keyboard.key'Address, Keyboard'Address) = 28, "key offset");
   Check (Offset (Keyboard.down'Address, Keyboard'Address) = 36, "down offset");

   --  Unchecked_Union members overlay at offset zero and are freely readable.
   Event.key.type_v := EVENT_KEY_DOWN;
   Event.key.timestamp := 123;
   Event.key.key := Keycode (16#61#);
   Check (Event.type_v = EVENT_KEY_DOWN, "Event.type overlays key.type");
   Check (Event.key.key = 16#61#, "Event.key field");
   Check (Event.common.timestamp = 123, "Event.common overlays key");
   Event.quit.type_v := EVENT_QUIT;
   Check (Event.type_v = EVENT_QUIT, "Event.quit overlays type");
   Event.padding (0) := 16#AB#;
   Check (Event.padding (0) = 16#AB#, "Event padding");

   --  Nested anonymous unions of GamepadBinding.
   Binding.input_type := GAMEPAD_BINDTYPE_AXIS;
   Binding.output_type := GAMEPAD_BINDTYPE_BUTTON;
   Binding.input.axis.axis := 1;
   Binding.input.axis.axis_min := -100;
   Binding.input.axis.axis_max := 100;
   Binding.output.button := GAMEPAD_BUTTON_SOUTH;
   Check (Binding.input.axis.axis_max = 100, "GamepadBinding input axis");
   Check (Binding.output.button = GAMEPAD_BUTTON_SOUTH, "GamepadBinding output");

   --  Named union HapticEffect.
   Haptic.constant_v.type_v := HAPTIC_CONSTANT;
   Haptic.constant_v.length := 500;
   Check (Haptic.type_v = HAPTIC_CONSTANT, "HapticEffect type overlay");
   Check (Haptic.constant_v.length = 500, "HapticEffect field");

   Put_Line ("AdaSdl3 layout test: PASS");
end Test_Layout;
