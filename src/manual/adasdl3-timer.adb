package body Adasdl3.Timer is

   use type Uint64;

   function SDL_MS_TO_NS (MS : Uint64) return Uint64 is
     (MS * 1_000_000);

   function SDL_US_TO_NS (US : Uint64) return Uint64 is
     (US * 1_000);

   function SDL_NS_TO_MS (NS : Uint64) return Uint64 is
     (NS / 1_000_000);

   function SDL_NS_TO_US (NS : Uint64) return Uint64 is
     (NS / 1_000);

   function SDL_NS_TO_SECONDS (NS : Uint64) return Uint64 is
     (NS / 1_000_000_000);

end Adasdl3.Timer;
