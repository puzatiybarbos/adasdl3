package body Adasdl3.Bits is

   use type C_Int;
   use type Uint32;

   function SDL_MostSignificantBitIndex32 (x : Uint32) return C_Int is
      V : Uint32 := x;
      R : C_Int := -1;
   begin
      if V = 0 then
         return -1;
      end if;
      while V /= 0 loop
         R := R + 1;
         V := V / 2;
      end loop;
      return R;
   end SDL_MostSignificantBitIndex32;

   function SDL_HasExactlyOneBitSet32 (x : Uint32) return Bool is
   begin
      return Bool (x /= 0 and then (x and (x - 1)) = 0);
   end SDL_HasExactlyOneBitSet32;

end Adasdl3.Bits;
