with Adasdl3;

package Callback_Support is
   Timer_Ticks : Natural := 0;
   Thread_Ran : Boolean := False;
   Thread_Result : Integer := 0;
   Filter_Count : Natural := 0;

   function Timer_Cb
     (userdata : Adasdl3.Void_Pointer;
      timerID : Adasdl3.SDL_TimerID;
      interval : Adasdl3.Uint32) return Adasdl3.Uint32
     with Convention => C;

   function Thread_Cb (data : Adasdl3.Void_Pointer) return Adasdl3.C_Int
     with Convention => C;

   function Filter_Cb
     (userdata : Adasdl3.Void_Pointer;
      event : access Adasdl3.SDL_Event) return Adasdl3.Bool
     with Convention => C;
end Callback_Support;
