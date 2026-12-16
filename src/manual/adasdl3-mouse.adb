package body Adasdl3.Mouse is

   function SDL_BUTTON_MASK (X : Uint32) return Uint32 is
   begin
      return Uint32 (2 ** (Natural (X) - 1));
   end SDL_BUTTON_MASK;

end Adasdl3.Mouse;
