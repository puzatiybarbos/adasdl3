with System;

package body Adasdl3.Threads is

   function CreateThread
     (fn : ThreadFunction; name : C_String; data : Void_Pointer)
      return Thread_Access
   is
   begin
      return CreateThreadRuntime
        (fn, name, data, System.Null_Address, System.Null_Address);
   end CreateThread;

   function CreateThreadWithProperties
     (props : PropertiesID) return Thread_Access
   is
   begin
      return CreateThreadWithPropertiesRuntime
        (props, System.Null_Address, System.Null_Address);
   end CreateThreadWithProperties;

end Adasdl3.Threads;
