package body Adasdl3.Pixels is

   use type Uint32;


   function Raw_Format (format : PixelFormat) return Uint32 is
     (Uint32 (PixelFormat'Enum_Rep (format)));

   function Raw_Colorspace (cspace : Colorspace) return Uint32 is
     (Uint32 (Colorspace'Enum_Rep (cspace)));

   function PIXELFLAG (format : PixelFormat) return Uint32 is
     ((Raw_Format (format) / 2 ** 28) and 16#0F#);

   function PIXELTYPE (format : PixelFormat) return Adasdl3.PixelType is
     (Adasdl3.PixelType'Enum_Val ((Raw_Format (format) / 2 ** 24) and 16#0F#));

   function PIXELORDER (format : PixelFormat) return Uint32 is
     ((Raw_Format (format) / 2 ** 20) and 16#0F#);

   function PIXELLAYOUT (format : PixelFormat) return Uint32 is
     ((Raw_Format (format) / 2 ** 16) and 16#0F#);

   function ISPIXELFORMAT_FOURCC (format : PixelFormat) return Bool is
     (Bool (format /= PIXELFORMAT_UNKNOWN
            and then PIXELFLAG (format) /= 1));

   function BITSPERPIXEL (format : PixelFormat) return Uint32 is
   begin
      if ISPIXELFORMAT_FOURCC (format) then
         return 0;
      end if;
      return (Raw_Format (format) / 2 ** 8) and 16#FF#;
   end BITSPERPIXEL;

   function BYTESPERPIXEL (format : PixelFormat) return Uint32 is
   begin
      if ISPIXELFORMAT_FOURCC (format) then
         if format = PIXELFORMAT_YUY2
           or else format = PIXELFORMAT_UYVY
           or else format = PIXELFORMAT_YVYU
           or else format = PIXELFORMAT_P010
         then
            return 2;
         else
            return 1;
         end if;
      end if;
      return Raw_Format (format) and 16#FF#;
   end BYTESPERPIXEL;

   function ISPIXELFORMAT_INDEXED (format : PixelFormat) return Bool is
      T : constant Adasdl3.PixelType := PIXELTYPE (format);
   begin
      return Bool
        (not Boolean (ISPIXELFORMAT_FOURCC (format))
         and then (T = PIXELTYPE_INDEX1
                   or else T = PIXELTYPE_INDEX2
                   or else T = PIXELTYPE_INDEX4
                   or else T = PIXELTYPE_INDEX8));
   end ISPIXELFORMAT_INDEXED;

   function ISPIXELFORMAT_PACKED (format : PixelFormat) return Bool is
      T : constant Adasdl3.PixelType := PIXELTYPE (format);
   begin
      return Bool
        (not Boolean (ISPIXELFORMAT_FOURCC (format))
         and then (T = PIXELTYPE_PACKED8
                   or else T = PIXELTYPE_PACKED16
                   or else T = PIXELTYPE_PACKED32));
   end ISPIXELFORMAT_PACKED;

   function ISPIXELFORMAT_ARRAY (format : PixelFormat) return Bool is
      T : constant Adasdl3.PixelType := PIXELTYPE (format);
   begin
      return Bool
        (not Boolean (ISPIXELFORMAT_FOURCC (format))
         and then (T = PIXELTYPE_ARRAYU8
                   or else T = PIXELTYPE_ARRAYU16
                   or else T = PIXELTYPE_ARRAYU32
                   or else T = PIXELTYPE_ARRAYF16
                   or else T = PIXELTYPE_ARRAYF32));
   end ISPIXELFORMAT_ARRAY;

   function ISPIXELFORMAT_10BIT (format : PixelFormat) return Bool is
   begin
      return Bool
        (not Boolean (ISPIXELFORMAT_FOURCC (format))
         and then PIXELTYPE (format) = PIXELTYPE_PACKED32
         and then PIXELLAYOUT (format) =
           Uint32 (PackedLayout'Enum_Rep (PACKEDLAYOUT_2101010)));
   end ISPIXELFORMAT_10BIT;

   function ISPIXELFORMAT_FLOAT (format : PixelFormat) return Bool is
      T : constant Adasdl3.PixelType := PIXELTYPE (format);
   begin
      return Bool
        (not Boolean (ISPIXELFORMAT_FOURCC (format))
         and then (T = PIXELTYPE_ARRAYF16
                   or else T = PIXELTYPE_ARRAYF32));
   end ISPIXELFORMAT_FLOAT;

   function ISPIXELFORMAT_ALPHA (format : PixelFormat) return Bool is
      Order : constant Uint32 := PIXELORDER (format);
   begin
      return Bool
        ((Boolean (ISPIXELFORMAT_PACKED (format))
          and then (Order = Uint32 (PackedOrder'Enum_Rep (PACKEDORDER_ARGB))
                    or else Order = Uint32 (PackedOrder'Enum_Rep (PACKEDORDER_RGBA))
                    or else Order = Uint32 (PackedOrder'Enum_Rep (PACKEDORDER_ABGR))
                    or else Order = Uint32 (PackedOrder'Enum_Rep (PACKEDORDER_BGRA))))
         or else
         (Boolean (ISPIXELFORMAT_ARRAY (format))
          and then (Order = Uint32 (ArrayOrder'Enum_Rep (ARRAYORDER_ARGB))
                    or else Order = Uint32 (ArrayOrder'Enum_Rep (ARRAYORDER_RGBA))
                    or else Order = Uint32 (ArrayOrder'Enum_Rep (ARRAYORDER_ABGR))
                    or else Order = Uint32 (ArrayOrder'Enum_Rep (ARRAYORDER_BGRA)))));
   end ISPIXELFORMAT_ALPHA;

   function COLORSPACETYPE (cspace : Colorspace) return ColorType is
     (ColorType'Enum_Val ((Raw_Colorspace (cspace) / 2 ** 28) and 16#0F#));

   function COLORSPACERANGE (cspace : Colorspace) return ColorRange is
     (ColorRange'Enum_Val ((Raw_Colorspace (cspace) / 2 ** 24) and 16#0F#));

   function COLORSPACECHROMA (cspace : Colorspace) return ChromaLocation is
     (ChromaLocation'Enum_Val ((Raw_Colorspace (cspace) / 2 ** 20) and 16#0F#));

   function COLORSPACEPRIMARIES (cspace : Colorspace) return ColorPrimaries is
     (ColorPrimaries'Enum_Val ((Raw_Colorspace (cspace) / 2 ** 10) and 16#1F#));

   function COLORSPACETRANSFER (cspace : Colorspace)
      return TransferCharacteristics
   is
     (TransferCharacteristics'Enum_Val ((Raw_Colorspace (cspace) / 2 ** 5) and 16#1F#));

   function COLORSPACEMATRIX (cspace : Colorspace)
      return MatrixCoefficients
   is
     (MatrixCoefficients'Enum_Val (Raw_Colorspace (cspace) and 16#1F#));

   function ISCOLORSPACE_MATRIX_BT601 (cspace : Colorspace) return Bool is
      M : constant MatrixCoefficients := COLORSPACEMATRIX (cspace);
   begin
      return Bool
        (M = MATRIX_COEFFICIENTS_BT601
         or else M = MATRIX_COEFFICIENTS_BT470BG);
   end ISCOLORSPACE_MATRIX_BT601;

   function ISCOLORSPACE_MATRIX_BT709 (cspace : Colorspace) return Bool is
     (Bool (COLORSPACEMATRIX (cspace) = MATRIX_COEFFICIENTS_BT709));

   function ISCOLORSPACE_MATRIX_BT2020_NCL (cspace : Colorspace) return Bool is
     (Bool (COLORSPACEMATRIX (cspace) = MATRIX_COEFFICIENTS_BT2020_NCL));

   function ISCOLORSPACE_LIMITED_RANGE (cspace : Colorspace) return Bool is
     (Bool (COLORSPACERANGE (cspace) /= COLOR_RANGE_FULL));

   function ISCOLORSPACE_FULL_RANGE (cspace : Colorspace) return Bool is
     (Bool (COLORSPACERANGE (cspace) = COLOR_RANGE_FULL));

end Adasdl3.Pixels;
