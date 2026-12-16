package body Adasdl3.Keyboard is

   use type Keycode;

   function SCANCODE_TO_KEYCODE (X : Scancode) return Keycode is
      V : constant Keycode := Keycode (Scancode'Enum_Rep (X));
   begin
      return V or 16#4000_0000#;
   end SCANCODE_TO_KEYCODE;

end Adasdl3.Keyboard;
