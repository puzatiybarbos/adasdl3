package body Adasdl3.Surface is

   use type Uint32;

   function SDL_MUSTLOCK (S : access SDL_Surface) return Bool is
   begin
      return Bool ((S.flags and SDL_SURFACE_LOCK_NEEDED) = SDL_SURFACE_LOCK_NEEDED);
   end SDL_MUSTLOCK;

end Adasdl3.Surface;
