with Interfaces.C.Strings;

package body Adasdl3.Error is

   function C_Set_Error (Message : C_String) return Bool
     with Import => True, Convention => C,
          External_Name => "adasdl3_set_error_message";

   function SDL_SetError (Message : String) return Bool is
      C : C_String := Interfaces.C.Strings.New_String (Message);
      R : Bool;
   begin
      R := C_Set_Error (C);
      Interfaces.C.Strings.Free (C);
      return R;
   end SDL_SetError;

end Adasdl3.Error;
