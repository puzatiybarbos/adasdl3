package body Adasdl3.Audio is

   use type C_Int;
   use type Uint32;

   function Raw (x : SDL_AudioFormat) return Uint32 is
     (Uint32 (SDL_AudioFormat'Enum_Rep (x)));

   function SDL_AUDIO_BITSIZE (x : SDL_AudioFormat) return C_Int is
     (C_Int (Raw (x) and 16#FF#));

   function SDL_AUDIO_BYTESIZE (x : SDL_AudioFormat) return C_Int is
     (SDL_AUDIO_BITSIZE (x) / 8);

   function SDL_AUDIO_ISFLOAT (x : SDL_AudioFormat) return Bool is
     (Bool ((Raw (x) and 16#100#) /= 0));

   function SDL_AUDIO_ISINT (x : SDL_AudioFormat) return Bool is
     (Bool (not SDL_AUDIO_ISFLOAT (x)));

   function SDL_AUDIO_ISSIGNED (x : SDL_AudioFormat) return Bool is
     (Bool ((Raw (x) and 16#8000#) /= 0));

   function SDL_AUDIO_ISUNSIGNED (x : SDL_AudioFormat) return Bool is
     (Bool (not SDL_AUDIO_ISSIGNED (x)));

   function SDL_AUDIO_ISBIGENDIAN (x : SDL_AudioFormat) return Bool is
     (Bool ((Raw (x) and 16#1000#) /= 0));

   function SDL_AUDIO_ISLITTLEENDIAN (x : SDL_AudioFormat) return Bool is
     (Bool (not SDL_AUDIO_ISBIGENDIAN (x)));

   function SDL_AUDIO_FRAMESIZE (spec : SDL_AudioSpec) return C_Int is
     (SDL_AUDIO_BYTESIZE (spec.format) * spec.channels);

end Adasdl3.Audio;
