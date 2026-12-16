package body Adasdl3.Atomic is

   use type C_Int;

   function SDL_AtomicIncRef (a : access SDL_AtomicInt) return C_Int is
   begin
      return SDL_AddAtomicInt (a, 1);
   end SDL_AtomicIncRef;

   function SDL_AtomicDecRef (a : access SDL_AtomicInt) return Bool is
   begin
      return Bool (SDL_AddAtomicInt (a, -1) = 1);
   end SDL_AtomicDecRef;

end Adasdl3.Atomic;
