with System;

package body Adasdl3.Thread is

   function SDL_CreateThread
     (fn : SDL_ThreadFunction; name : C_String; data : Void_Pointer)
      return SDL_Thread_Access
   is
   begin
      return SDL_CreateThreadRuntime
        (fn, name, data, System.Null_Address, System.Null_Address);
   end SDL_CreateThread;

   function SDL_CreateThreadWithProperties
     (props : SDL_PropertiesID) return SDL_Thread_Access
   is
   begin
      return SDL_CreateThreadWithPropertiesRuntime
        (props, System.Null_Address, System.Null_Address);
   end SDL_CreateThreadWithProperties;

end Adasdl3.Thread;
