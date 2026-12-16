--  Helpers for indexing C pointers to arrays returned by SDL (for example
--  SDL_GetDisplays / SDL_GetWindows).  SDL returns a thin pointer plus a
--  count; these helpers perform the pointer arithmetic in a checked way
--  while keeping the element access type.
--
--  Example:
--     package Display_Pointers is new Adasdl3.Arrays
--       (SDL_DisplayID, SDL_DisplayID_Access);
--     Count : aliased C_Int;
--     P : constant SDL_DisplayID_Access := SDL_GetDisplays (Count'Access);
--     First : SDL_DisplayID := Display_Pointers.Get (P, 0);
generic
   type Element is private;
   type Element_Access is access all Element;
package Adasdl3.Arrays is
   --  Return an access value for Base (Index), i.e. the Index'th element
   --  (zero based) starting at Base.
   function Element_At
     (Base : Element_Access; Index : C_Size_T) return Element_Access;

   --  Read or write the Index'th element.  The caller is responsible for
   --  keeping Index within the array bounds reported by SDL.
   function Get (Base : Element_Access; Index : C_Size_T) return Element;
   procedure Set
     (Base : Element_Access; Index : C_Size_T; Value : Element);

   --  Convert a typed pointer to the untyped SDL pointer type (for example
   --  for passing a returned array to SDL_free).
   function As_Void_Pointer (Base : Element_Access) return Void_Pointer;
end Adasdl3.Arrays;
