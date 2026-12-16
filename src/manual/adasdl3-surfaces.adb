package body Adasdl3.Surfaces is

   use type Uint32;

   function MUSTLOCK (S : access Surface) return Bool is
   begin
      return Bool ((S.flags and SURFACE_LOCK_NEEDED) = SURFACE_LOCK_NEEDED);
   end MUSTLOCK;

end Adasdl3.Surfaces;
