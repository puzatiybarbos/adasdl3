with Ada.Unchecked_Conversion;
with System;
with System.Storage_Elements;

package body Adasdl3.Arrays is

   function To_Address is new Ada.Unchecked_Conversion
     (Element_Access, System.Address);
   function To_Access is new Ada.Unchecked_Conversion
     (System.Address, Element_Access);

   function Element_At
     (Base : Element_Access; Index : C_Size_T) return Element_Access
   is
      use type System.Storage_Elements.Storage_Offset;
      Offset : constant System.Storage_Elements.Storage_Offset :=
        System.Storage_Elements.Storage_Offset (Index)
          * System.Storage_Elements.Storage_Offset (Element'Size / 8);
   begin
      return To_Access (To_Address (Base) + Offset);
   end Element_At;

   function Get (Base : Element_Access; Index : C_Size_T) return Element is
   begin
      return Element_At (Base, Index).all;
   end Get;

   procedure Set
     (Base : Element_Access; Index : C_Size_T; Value : Element)
   is
   begin
      Element_At (Base, Index).all := Value;
   end Set;

   function As_Void_Pointer (Base : Element_Access) return Void_Pointer is
     (To_Address (Base));

end Adasdl3.Arrays;
