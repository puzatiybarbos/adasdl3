with Ada.Text_IO;
with Interfaces.C.Strings;
with System;
with Adasdl3;
with Adasdl3.Events;
with Adasdl3.Init;
with Adasdl3.Thread;
with Adasdl3.Timer;
with Callback_Support;

procedure Test_Callbacks is
   use Ada.Text_IO;
   use type Adasdl3.Bool;
   use type Adasdl3.C_Int;
   use type Adasdl3.Uint32;
   use type Adasdl3.Uint64;
   use type Adasdl3.SDL_TimerID;
   use type Adasdl3.SDL_Thread_Access;
   use type Adasdl3.SDL_InitFlags;

   procedure Check (Condition : Boolean; Message : String) is
   begin
      if not Condition then
         Put_Line ("FAIL: " & Message);
         raise Program_Error;
      end if;
   end Check;

   Name : Adasdl3.C_String := Interfaces.C.Strings.New_String ("adasdl3-thread");
   Timer_ID : Adasdl3.SDL_TimerID;
   Thread : Adasdl3.SDL_Thread_Access;
   Status : aliased Adasdl3.C_Int;
   Ev : aliased Adasdl3.SDL_Event;
   T0 : Adasdl3.Uint64;
begin
   Check (Adasdl3.Init.SDL_Init (Adasdl3.SDL_INIT_EVENTS), "SDL_Init");

   Timer_ID := Adasdl3.Timer.SDL_AddTimer
     (5, Callback_Support.Timer_Cb'Access, System.Null_Address);
   Check (Timer_ID /= 0, "AddTimer");
   T0 := Adasdl3.Timer.SDL_GetTicks;
   while Callback_Support.Timer_Ticks < 3
     and then Adasdl3.Timer.SDL_GetTicks < T0 + 2_000
   loop
      Adasdl3.Timer.SDL_Delay (2);
   end loop;
   Check (Callback_Support.Timer_Ticks >= 3, "timer callback fired three times");

   Thread := Adasdl3.Thread.SDL_CreateThread
     (Callback_Support.Thread_Cb'Access, Name, System.Null_Address);
   Check (Thread /= null, "CreateThread");
   Adasdl3.Thread.SDL_WaitThread (Thread, Status'Access);
   Check (Status = 7, "thread return value");
   Check (Callback_Support.Thread_Ran, "thread callback ran");
   Check (Callback_Support.Thread_Result = 42, "thread callback data");

   Adasdl3.Events.SDL_SetEventFilter
     (Callback_Support.Filter_Cb'Access, System.Null_Address);
   Ev.user.type_v := Adasdl3.SDL_EVENT_USER;
   Ev.user.reserved := 0;
   Ev.user.timestamp := 0;
   Ev.user.windowID := 0;
   Ev.user.code := 99;
   Ev.user.data1 := System.Null_Address;
   Ev.user.data2 := System.Null_Address;
   Check (Adasdl3.Events.SDL_PushEvent (Ev'Access), "PushEvent");
   Adasdl3.Events.SDL_PumpEvents;
   while Adasdl3.Events.SDL_PollEvent (Ev'Access) loop
      null;
   end loop;
   Check (Callback_Support.Filter_Count >= 1, "event filter callback");

   Adasdl3.Events.SDL_SetEventFilter (null, System.Null_Address);
   Adasdl3.Init.SDL_Quit;
   Interfaces.C.Strings.Free (Name);
   Put_Line ("AdaSdl3 callback test: PASS");
end Test_Callbacks;
