with Ada.Text_IO;
with Interfaces.C.Strings;
with System;
with Adasdl3;
with Adasdl3.Events;
with Adasdl3.Init;
with Adasdl3.Threads;
with Adasdl3.Timer;
with Callback_Support;

procedure Test_Callbacks is
   use Ada.Text_IO;
   use type Adasdl3.Bool;
   use type Adasdl3.C_Int;
   use type Adasdl3.Uint32;
   use type Adasdl3.Uint64;
   use type Adasdl3.TimerID;
   use type Adasdl3.Thread_Access;
   use type Adasdl3.InitFlags;

   procedure Check (Condition : Boolean; Message : String) is
   begin
      if not Condition then
         Put_Line ("FAIL: " & Message);
         raise Program_Error;
      end if;
   end Check;

   procedure Check (Condition : Adasdl3.Bool; Message : String) is
   begin
      Check (Boolean (Condition), Message);
   end Check;

   Name : Adasdl3.C_String := Interfaces.C.Strings.New_String ("adasdl3-thread");
   Timer_ID : Adasdl3.TimerID;
   Thread : Adasdl3.Thread_Access;
   Status : aliased Adasdl3.C_Int;
   Ev : aliased Adasdl3.Event;
   T0 : Adasdl3.Uint64;
begin
   Check (Adasdl3.Init.Init (Adasdl3.INIT_EVENTS), "Init");

   Timer_ID := Adasdl3.Timer.AddTimer
     (5, Callback_Support.Timer_Cb'Access, System.Null_Address);
   Check (Timer_ID /= 0, "AddTimer");
   T0 := Adasdl3.Timer.GetTicks;
   while Callback_Support.Timer_Ticks < 3
     and then Adasdl3.Timer.GetTicks < T0 + 2_000
   loop
      Adasdl3.Timer.Delay_v (2);
   end loop;
   Check (Callback_Support.Timer_Ticks >= 3, "timer callback fired three times");

   Thread := Adasdl3.Threads.CreateThread
     (Callback_Support.Thread_Cb'Access, Name, System.Null_Address);
   Check (Thread /= null, "CreateThread");
   Adasdl3.Threads.WaitThread (Thread, Status'Access);
   Check (Status = 7, "thread return value");
   Check (Callback_Support.Thread_Ran, "thread callback ran");
   Check (Callback_Support.Thread_Result = 42, "thread callback data");

   Adasdl3.Events.SetEventFilter
     (Callback_Support.Filter_Cb'Access, System.Null_Address);
   Ev.user.type_v := Adasdl3.EVENT_USER;
   Ev.user.reserved := 0;
   Ev.user.timestamp := 0;
   Ev.user.windowID := 0;
   Ev.user.code := 99;
   Ev.user.data1 := System.Null_Address;
   Ev.user.data2 := System.Null_Address;
   Check (Adasdl3.Events.PushEvent (Ev'Access), "PushEvent");
   Adasdl3.Events.PumpEvents;
   while Adasdl3.Events.PollEvent (Ev'Access) loop
      null;
   end loop;
   Check (Callback_Support.Filter_Count >= 1, "event filter callback");

   Adasdl3.Events.SetEventFilter (null, System.Null_Address);
   Adasdl3.Init.Quit;
   Interfaces.C.Strings.Free (Name);
   Put_Line ("AdaSdl3 callback test: PASS");
end Test_Callbacks;
