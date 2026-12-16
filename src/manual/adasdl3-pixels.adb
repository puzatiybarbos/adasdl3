package body Adasdl3.Pixels is

   use type Uint32;


   function Raw_Format (format : SDL_PixelFormat) return Uint32 is
     (Uint32 (SDL_PixelFormat'Enum_Rep (format)));

   function Raw_Colorspace (cspace : SDL_Colorspace) return Uint32 is
     (Uint32 (SDL_Colorspace'Enum_Rep (cspace)));

   function SDL_PIXELFLAG (format : SDL_PixelFormat) return Uint32 is
     ((Raw_Format (format) / 2 ** 28) and 16#0F#);

   function SDL_PIXELTYPE (format : SDL_PixelFormat) return Adasdl3.SDL_PixelType is
     (Adasdl3.SDL_PixelType'Enum_Val ((Raw_Format (format) / 2 ** 24) and 16#0F#));

   function SDL_PIXELORDER (format : SDL_PixelFormat) return Uint32 is
     ((Raw_Format (format) / 2 ** 20) and 16#0F#);

   function SDL_PIXELLAYOUT (format : SDL_PixelFormat) return Uint32 is
     ((Raw_Format (format) / 2 ** 16) and 16#0F#);

   function SDL_ISPIXELFORMAT_FOURCC (format : SDL_PixelFormat) return Bool is
     (Bool (format /= SDL_PIXELFORMAT_UNKNOWN
            and then SDL_PIXELFLAG (format) /= 1));

   function SDL_BITSPERPIXEL (format : SDL_PixelFormat) return Uint32 is
   begin
      if SDL_ISPIXELFORMAT_FOURCC (format) then
         return 0;
      end if;
      return (Raw_Format (format) / 2 ** 8) and 16#FF#;
   end SDL_BITSPERPIXEL;

   function SDL_BYTESPERPIXEL (format : SDL_PixelFormat) return Uint32 is
   begin
      if SDL_ISPIXELFORMAT_FOURCC (format) then
         if format = SDL_PIXELFORMAT_YUY2
           or else format = SDL_PIXELFORMAT_UYVY
           or else format = SDL_PIXELFORMAT_YVYU
           or else format = SDL_PIXELFORMAT_P010
         then
            return 2;
         else
            return 1;
         end if;
      end if;
      return Raw_Format (format) and 16#FF#;
   end SDL_BYTESPERPIXEL;

   function SDL_ISPIXELFORMAT_INDEXED (format : SDL_PixelFormat) return Bool is
      T : constant Adasdl3.SDL_PixelType := SDL_PIXELTYPE (format);
   begin
      return Bool
        (not SDL_ISPIXELFORMAT_FOURCC (format)
         and then (T = SDL_PIXELTYPE_INDEX1
                   or else T = SDL_PIXELTYPE_INDEX2
                   or else T = SDL_PIXELTYPE_INDEX4
                   or else T = SDL_PIXELTYPE_INDEX8));
   end SDL_ISPIXELFORMAT_INDEXED;

   function SDL_ISPIXELFORMAT_PACKED (format : SDL_PixelFormat) return Bool is
      T : constant Adasdl3.SDL_PixelType := SDL_PIXELTYPE (format);
   begin
      return Bool
        (not SDL_ISPIXELFORMAT_FOURCC (format)
         and then (T = SDL_PIXELTYPE_PACKED8
                   or else T = SDL_PIXELTYPE_PACKED16
                   or else T = SDL_PIXELTYPE_PACKED32));
   end SDL_ISPIXELFORMAT_PACKED;

   function SDL_ISPIXELFORMAT_ARRAY (format : SDL_PixelFormat) return Bool is
      T : constant Adasdl3.SDL_PixelType := SDL_PIXELTYPE (format);
   begin
      return Bool
        (not SDL_ISPIXELFORMAT_FOURCC (format)
         and then (T = SDL_PIXELTYPE_ARRAYU8
                   or else T = SDL_PIXELTYPE_ARRAYU16
                   or else T = SDL_PIXELTYPE_ARRAYU32
                   or else T = SDL_PIXELTYPE_ARRAYF16
                   or else T = SDL_PIXELTYPE_ARRAYF32));
   end SDL_ISPIXELFORMAT_ARRAY;

   function SDL_ISPIXELFORMAT_10BIT (format : SDL_PixelFormat) return Bool is
   begin
      return Bool
        (not SDL_ISPIXELFORMAT_FOURCC (format)
         and then SDL_PIXELTYPE (format) = SDL_PIXELTYPE_PACKED32
         and then SDL_PIXELLAYOUT (format) =
           Uint32 (SDL_PackedLayout'Enum_Rep (SDL_PACKEDLAYOUT_2101010)));
   end SDL_ISPIXELFORMAT_10BIT;

   function SDL_ISPIXELFORMAT_FLOAT (format : SDL_PixelFormat) return Bool is
      T : constant Adasdl3.SDL_PixelType := SDL_PIXELTYPE (format);
   begin
      return Bool
        (not SDL_ISPIXELFORMAT_FOURCC (format)
         and then (T = SDL_PIXELTYPE_ARRAYF16
                   or else T = SDL_PIXELTYPE_ARRAYF32));
   end SDL_ISPIXELFORMAT_FLOAT;

   function SDL_ISPIXELFORMAT_ALPHA (format : SDL_PixelFormat) return Bool is
      Order : constant Uint32 := SDL_PIXELORDER (format);
   begin
      return Bool
        ((SDL_ISPIXELFORMAT_PACKED (format)
          and then (Order = Uint32 (SDL_PackedOrder'Enum_Rep (SDL_PACKEDORDER_ARGB))
                    or else Order = Uint32 (SDL_PackedOrder'Enum_Rep (SDL_PACKEDORDER_RGBA))
                    or else Order = Uint32 (SDL_PackedOrder'Enum_Rep (SDL_PACKEDORDER_ABGR))
                    or else Order = Uint32 (SDL_PackedOrder'Enum_Rep (SDL_PACKEDORDER_BGRA))))
         or else
         (SDL_ISPIXELFORMAT_ARRAY (format)
          and then (Order = Uint32 (SDL_ArrayOrder'Enum_Rep (SDL_ARRAYORDER_ARGB))
                    or else Order = Uint32 (SDL_ArrayOrder'Enum_Rep (SDL_ARRAYORDER_RGBA))
                    or else Order = Uint32 (SDL_ArrayOrder'Enum_Rep (SDL_ARRAYORDER_ABGR))
                    or else Order = Uint32 (SDL_ArrayOrder'Enum_Rep (SDL_ARRAYORDER_BGRA)))));
   end SDL_ISPIXELFORMAT_ALPHA;

   function SDL_COLORSPACETYPE (cspace : SDL_Colorspace) return SDL_ColorType is
     (SDL_ColorType'Enum_Val ((Raw_Colorspace (cspace) / 2 ** 28) and 16#0F#));

   function SDL_COLORSPACERANGE (cspace : SDL_Colorspace) return SDL_ColorRange is
     (SDL_ColorRange'Enum_Val ((Raw_Colorspace (cspace) / 2 ** 24) and 16#0F#));

   function SDL_COLORSPACECHROMA (cspace : SDL_Colorspace) return SDL_ChromaLocation is
     (SDL_ChromaLocation'Enum_Val ((Raw_Colorspace (cspace) / 2 ** 20) and 16#0F#));

   function SDL_COLORSPACEPRIMARIES (cspace : SDL_Colorspace) return SDL_ColorPrimaries is
     (SDL_ColorPrimaries'Enum_Val ((Raw_Colorspace (cspace) / 2 ** 10) and 16#1F#));

   function SDL_COLORSPACETRANSFER (cspace : SDL_Colorspace)
      return SDL_TransferCharacteristics
   is
     (SDL_TransferCharacteristics'Enum_Val ((Raw_Colorspace (cspace) / 2 ** 5) and 16#1F#));

   function SDL_COLORSPACEMATRIX (cspace : SDL_Colorspace)
      return SDL_MatrixCoefficients
   is
     (SDL_MatrixCoefficients'Enum_Val (Raw_Colorspace (cspace) and 16#1F#));

   function SDL_ISCOLORSPACE_MATRIX_BT601 (cspace : SDL_Colorspace) return Bool is
      M : constant SDL_MatrixCoefficients := SDL_COLORSPACEMATRIX (cspace);
   begin
      return Bool
        (M = SDL_MATRIX_COEFFICIENTS_BT601
         or else M = SDL_MATRIX_COEFFICIENTS_BT470BG);
   end SDL_ISCOLORSPACE_MATRIX_BT601;

   function SDL_ISCOLORSPACE_MATRIX_BT709 (cspace : SDL_Colorspace) return Bool is
     (Bool (SDL_COLORSPACEMATRIX (cspace) = SDL_MATRIX_COEFFICIENTS_BT709));

   function SDL_ISCOLORSPACE_MATRIX_BT2020_NCL (cspace : SDL_Colorspace) return Bool is
     (Bool (SDL_COLORSPACEMATRIX (cspace) = SDL_MATRIX_COEFFICIENTS_BT2020_NCL));

   function SDL_ISCOLORSPACE_LIMITED_RANGE (cspace : SDL_Colorspace) return Bool is
     (Bool (SDL_COLORSPACERANGE (cspace) /= SDL_COLOR_RANGE_FULL));

   function SDL_ISCOLORSPACE_FULL_RANGE (cspace : SDL_Colorspace) return Bool is
     (Bool (SDL_COLORSPACERANGE (cspace) = SDL_COLOR_RANGE_FULL));

end Adasdl3.Pixels;
