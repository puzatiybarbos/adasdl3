package body Adasdl3.Keyboard is

   use type SDL_Keycode;

   function SDL_SCANCODE_TO_KEYCODE (X : SDL_Scancode) return SDL_Keycode is
      V : constant SDL_Keycode := SDL_Keycode (SDL_Scancode'Enum_Rep (X));
   begin
      return V or 16#4000_0000#;
   end SDL_SCANCODE_TO_KEYCODE;

end Adasdl3.Keyboard;
