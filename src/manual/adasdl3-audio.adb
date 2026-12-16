package body Adasdl3.Audio is

   use type C_Int;
   use type Uint32;

   function Raw (x : AudioFormat) return Uint32 is
     (Uint32 (AudioFormat'Enum_Rep (x)));

   function AUDIO_BITSIZE (x : AudioFormat) return C_Int is
     (C_Int (Raw (x) and 16#FF#));

   function AUDIO_BYTESIZE (x : AudioFormat) return C_Int is
     (AUDIO_BITSIZE (x) / 8);

   function AUDIO_ISFLOAT (x : AudioFormat) return Bool is
     (Bool ((Raw (x) and 16#100#) /= 0));

   function AUDIO_ISINT (x : AudioFormat) return Bool is
     (Bool (not AUDIO_ISFLOAT (x)));

   function AUDIO_ISSIGNED (x : AudioFormat) return Bool is
     (Bool ((Raw (x) and 16#8000#) /= 0));

   function AUDIO_ISUNSIGNED (x : AudioFormat) return Bool is
     (Bool (not AUDIO_ISSIGNED (x)));

   function AUDIO_ISBIGENDIAN (x : AudioFormat) return Bool is
     (Bool ((Raw (x) and 16#1000#) /= 0));

   function AUDIO_ISLITTLEENDIAN (x : AudioFormat) return Bool is
     (Bool (not AUDIO_ISBIGENDIAN (x)));

   function AUDIO_FRAMESIZE (spec : AudioSpec) return C_Int is
     (AUDIO_BYTESIZE (spec.format) * spec.channels);

end Adasdl3.Audio;
