package body Adasdl3.Stdinc is

   use type Uint32;

   function SDL_size_mul_check_overflow
     (a : C_Size_T; b : C_Size_T; ret : access C_Size_T) return Bool
   is
      use type C_Size_T;
   begin
      if a /= 0 and then b > C_Size_T'Last / a then
         return False;
      end if;
      ret.all := a * b;
      return True;
   end SDL_size_mul_check_overflow;

   function SDL_size_mul_check_overflow_builtin
     (a : C_Size_T; b : C_Size_T; ret : access C_Size_T) return Bool
   is
   begin
      return SDL_size_mul_check_overflow (a, b, ret);
   end SDL_size_mul_check_overflow_builtin;

   function SDL_size_add_check_overflow
     (a : C_Size_T; b : C_Size_T; ret : access C_Size_T) return Bool
   is
      use type C_Size_T;
   begin
      if b > C_Size_T'Last - a then
         return False;
      end if;
      ret.all := a + b;
      return True;
   end SDL_size_add_check_overflow;

   function SDL_size_add_check_overflow_builtin
     (a : C_Size_T; b : C_Size_T; ret : access C_Size_T) return Bool
   is
   begin
      return SDL_size_add_check_overflow (a, b, ret);
   end SDL_size_add_check_overflow_builtin;

   function SDL_FOURCC (A, B, C, D : Uint8) return Uint32 is
     (Uint32 (A)
      or Uint32 (B) * 2 ** 8
      or Uint32 (C) * 2 ** 16
      or Uint32 (D) * 2 ** 24);

end Adasdl3.Stdinc;
