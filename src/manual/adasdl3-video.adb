package body Adasdl3.Video is

   use type C_Int;
   use type Uint32;

   function WINDOWPOS_UNDEFINED_DISPLAY (X : C_Int) return C_Int is
     (C_Int (Uint32 (16#1FFF_0000#) or Uint32 (X)));

   function WINDOWPOS_CENTERED_DISPLAY (X : C_Int) return C_Int is
     (C_Int (Uint32 (16#2FFF_0000#) or Uint32 (X)));

   function WINDOWPOS_ISUNDEFINED (X : C_Int) return Bool is
     (Bool ((Uint32 (X) and 16#FFFF_0000#) = 16#1FFF_0000#));

   function WINDOWPOS_ISCENTERED (X : C_Int) return Bool is
     (Bool ((Uint32 (X) and 16#FFFF_0000#) = 16#2FFF_0000#));

end Adasdl3.Video;
