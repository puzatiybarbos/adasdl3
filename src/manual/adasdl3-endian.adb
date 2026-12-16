with Ada.Unchecked_Conversion;
with System;

package body Adasdl3.Endian is

   use type Uint16;
   use type Uint32;
   use type Uint64;
   use type System.Bit_Order;

   function Swap16 (x : Uint16) return Uint16 is
     ((x / 2 ** 8) or (x * 2 ** 8));

   function Swap32 (x : Uint32) return Uint32 is
     (Uint32 (Swap16 (Uint16 (x and 16#FFFF#))) * 2 ** 16
      or Uint32 (Swap16 (Uint16 ((x / 2 ** 16) and 16#FFFF#))));

   function Swap64 (x : Uint64) return Uint64 is
     (Uint64 (Swap32 (Uint32 (x and 16#FFFF_FFFF#))) * 2 ** 32
      or Uint64 (Swap32 (Uint32 ((x / 2 ** 32) and 16#FFFF_FFFF#))));

   function SwapFloat (x : C_Float) return C_Float is
      function To_U32 is new Ada.Unchecked_Conversion (C_Float, Uint32);
      function To_Float is new Ada.Unchecked_Conversion (Uint32, C_Float);
   begin
      return To_Float (Swap32 (To_U32 (x)));
   end SwapFloat;

   function Swap16LE (x : Uint16) return Uint16 is
   begin
      if System.Default_Bit_Order = System.Low_Order_First then
         return x;
      else
         return Swap16 (x);
      end if;
   end Swap16LE;

   function Swap16BE (x : Uint16) return Uint16 is
   begin
      if System.Default_Bit_Order = System.High_Order_First then
         return x;
      else
         return Swap16 (x);
      end if;
   end Swap16BE;

   function Swap32LE (x : Uint32) return Uint32 is
   begin
      if System.Default_Bit_Order = System.Low_Order_First then
         return x;
      else
         return Swap32 (x);
      end if;
   end Swap32LE;

   function Swap32BE (x : Uint32) return Uint32 is
   begin
      if System.Default_Bit_Order = System.High_Order_First then
         return x;
      else
         return Swap32 (x);
      end if;
   end Swap32BE;

   function Swap64LE (x : Uint64) return Uint64 is
   begin
      if System.Default_Bit_Order = System.Low_Order_First then
         return x;
      else
         return Swap64 (x);
      end if;
   end Swap64LE;

   function Swap64BE (x : Uint64) return Uint64 is
   begin
      if System.Default_Bit_Order = System.High_Order_First then
         return x;
      else
         return Swap64 (x);
      end if;
   end Swap64BE;

   function SwapFloatLE (x : C_Float) return C_Float is
   begin
      if System.Default_Bit_Order = System.Low_Order_First then
         return x;
      else
         return SwapFloat (x);
      end if;
   end SwapFloatLE;

   function SwapFloatBE (x : C_Float) return C_Float is
   begin
      if System.Default_Bit_Order = System.High_Order_First then
         return x;
      else
         return SwapFloat (x);
      end if;
   end SwapFloatBE;

end Adasdl3.Endian;
