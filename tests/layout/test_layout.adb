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
   use type SDL_Keycode;

   procedure Check (Condition : Boolean; Message : String) is
   begin
      if not Condition then
         Put_Line ("FAIL: " & Message);
         raise Program_Error;
      end if;
   end Check;

   function Offset (Field, Obj : System.Address) return Integer is
     (Integer (SE.To_Integer (Field) - SE.To_Integer (Obj)));

   Keyboard : aliased SDL_KeyboardEvent;
   Event : aliased SDL_Event;
   Binding : aliased SDL_GamepadBinding;
   Haptic : aliased SDL_HapticEffect;
begin
   --  Sizes and alignments of representative C structs/unions.
   Check (SDL_Rect'Size / 8 = 16 and then SDL_Rect'Alignment = 4, "SDL_Rect layout");
   Check (SDL_FRect'Size / 8 = 16 and then SDL_FRect'Alignment = 4, "SDL_FRect layout");
   Check (SDL_AudioSpec'Size / 8 = 12 and then SDL_AudioSpec'Alignment = 4,
          "SDL_AudioSpec layout");
   Check (SDL_Vertex'Size / 8 = 32 and then SDL_Vertex'Alignment = 4, "SDL_Vertex layout");
   Check (SDL_Event'Size / 8 = 128 and then SDL_Event'Alignment = 8, "SDL_Event layout");
   Check (SDL_GamepadBinding'Size / 8 = 32 and then SDL_GamepadBinding'Alignment = 4,
          "SDL_GamepadBinding layout");
   Check (SDL_HapticEffect'Size / 8 = 72 and then SDL_HapticEffect'Alignment = 8,
          "SDL_HapticEffect layout");
   Check (SDL_IOStreamInterface'Size / 8 = 56
            and then SDL_IOStreamInterface'Alignment = 8,
          "SDL_IOStreamInterface layout");
   Check (SDL_StorageInterface'Size / 8 = 96 and then SDL_StorageInterface'Alignment = 8,
          "SDL_StorageInterface layout");
   Check (SDL_Surface'Size / 8 = 48 and then SDL_Surface'Alignment = 8,
          "SDL_Surface layout");
   Check (SDL_MessageBoxData'Size / 8 = 56 and then SDL_MessageBoxData'Alignment = 8,
          "SDL_MessageBoxData layout");

   --  Field offsets in a public event struct (with tail padding).
   Check (SDL_KeyboardEvent'Size / 8 = 40, "SDL_KeyboardEvent size");
   Check (Offset (Keyboard.windowID'Address, Keyboard'Address) = 16, "windowID offset");
   Check (Offset (Keyboard.scancode'Address, Keyboard'Address) = 24, "scancode offset");
   Check (Offset (Keyboard.key'Address, Keyboard'Address) = 28, "key offset");
   Check (Offset (Keyboard.down'Address, Keyboard'Address) = 36, "down offset");

   --  Unchecked_Union members overlay at offset zero and are freely readable.
   Event.key.type_v := SDL_EVENT_KEY_DOWN;
   Event.key.timestamp := 123;
   Event.key.key := SDL_Keycode (16#61#);
   Check (Event.type_v = SDL_EVENT_KEY_DOWN, "SDL_Event.type overlays key.type");
   Check (Event.key.key = 16#61#, "SDL_Event.key field");
   Check (Event.common.timestamp = 123, "SDL_Event.common overlays key");
   Event.quit.type_v := SDL_EVENT_QUIT;
   Check (Event.type_v = SDL_EVENT_QUIT, "SDL_Event.quit overlays type");
   Event.padding (0) := 16#AB#;
   Check (Event.padding (0) = 16#AB#, "SDL_Event padding");

   --  Nested anonymous unions of SDL_GamepadBinding.
   Binding.input_type := SDL_GAMEPAD_BINDTYPE_AXIS;
   Binding.output_type := SDL_GAMEPAD_BINDTYPE_BUTTON;
   Binding.input.axis.axis := 1;
   Binding.input.axis.axis_min := -100;
   Binding.input.axis.axis_max := 100;
   Binding.output.button := SDL_GAMEPAD_BUTTON_SOUTH;
   Check (Binding.input.axis.axis_max = 100, "GamepadBinding input axis");
   Check (Binding.output.button = SDL_GAMEPAD_BUTTON_SOUTH, "GamepadBinding output");

   --  Named union SDL_HapticEffect.
   Haptic.constant_v.type_v := SDL_HAPTIC_CONSTANT;
   Haptic.constant_v.length := 500;
   Check (Haptic.type_v = SDL_HAPTIC_CONSTANT, "HapticEffect type overlay");
   Check (Haptic.constant_v.length = 500, "HapticEffect field");

   Put_Line ("AdaSdl3 layout test: PASS");
end Test_Layout;
