package body Callback_Support is

   use Adasdl3;

   function Timer_Cb
     (userdata : Adasdl3.Void_Pointer;
      timerID : Adasdl3.TimerID;
      interval : Adasdl3.Uint32) return Adasdl3.Uint32
   is
      pragma Unreferenced (userdata, timerID);
   begin
      Timer_Ticks := Timer_Ticks + 1;
      if Timer_Ticks >= 3 then
         return 0;
      end if;
      return interval;
   end Timer_Cb;

   function Thread_Cb (data : Adasdl3.Void_Pointer) return Adasdl3.C_Int is
      pragma Unreferenced (data);
   begin
      Thread_Result := 42;
      Thread_Ran := True;
      return 7;
   end Thread_Cb;

   function Filter_Cb
     (userdata : Adasdl3.Void_Pointer;
      event : access Adasdl3.Event) return Adasdl3.Bool
   is
      pragma Unreferenced (userdata, event);
   begin
      Filter_Count := Filter_Count + 1;
      return True;
   end Filter_Cb;

end Callback_Support;
