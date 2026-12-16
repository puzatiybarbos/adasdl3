package body Adasdl3.Version is

   use type C_Int;

   function SDL_VERSIONNUM (major, minor, patch : C_Int) return C_Int is
     (major * 1_000_000 + minor * 1_000 + patch);

   function SDL_VERSIONNUM_MAJOR (version : C_Int) return C_Int is
     (version / 1_000_000);

   function SDL_VERSIONNUM_MINOR (version : C_Int) return C_Int is
     ((version / 1_000) mod 1_000);

   function SDL_VERSIONNUM_MICRO (version : C_Int) return C_Int is
     (version mod 1_000);

   function SDL_VERSION_ATLEAST (X, Y, Z : C_Int) return Bool is
     (Bool (SDL_VERSION >= SDL_VERSIONNUM (X, Y, Z)));

end Adasdl3.Version;
