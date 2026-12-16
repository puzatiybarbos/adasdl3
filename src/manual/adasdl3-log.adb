with Interfaces.C.Strings;

package body Adasdl3.Log is

   procedure C_Log_Message
     (Category : C_Int; Priority : C_Int; Message : C_String)
     with Import => True, Convention => C,
          External_Name => "adasdl3_log_message";

   procedure Log_With_Priority
     (Category : C_Int; Priority : SDL_LogPriority; Message : String)
   is
      C : C_String := Interfaces.C.Strings.New_String (Message);
   begin
      C_Log_Message (Category, C_Int (SDL_LogPriority'Enum_Rep (Priority)), C);
      Interfaces.C.Strings.Free (C);
   end Log_With_Priority;

   procedure SDL_Log (Message : String) is
   begin
      Log_With_Priority
        (C_Int (SDL_LogCategory'Enum_Rep (SDL_LOG_CATEGORY_APPLICATION)),
         SDL_LOG_PRIORITY_INFO, Message);
   end SDL_Log;

   procedure SDL_LogTrace (Category : C_Int; Message : String) is
   begin
      Log_With_Priority (Category, SDL_LOG_PRIORITY_TRACE, Message);
   end SDL_LogTrace;

   procedure SDL_LogVerbose (Category : C_Int; Message : String) is
   begin
      Log_With_Priority (Category, SDL_LOG_PRIORITY_VERBOSE, Message);
   end SDL_LogVerbose;

   procedure SDL_LogDebug (Category : C_Int; Message : String) is
   begin
      Log_With_Priority (Category, SDL_LOG_PRIORITY_DEBUG, Message);
   end SDL_LogDebug;

   procedure SDL_LogInfo (Category : C_Int; Message : String) is
   begin
      Log_With_Priority (Category, SDL_LOG_PRIORITY_INFO, Message);
   end SDL_LogInfo;

   procedure SDL_LogWarn (Category : C_Int; Message : String) is
   begin
      Log_With_Priority (Category, SDL_LOG_PRIORITY_WARN, Message);
   end SDL_LogWarn;

   procedure SDL_LogError (Category : C_Int; Message : String) is
   begin
      Log_With_Priority (Category, SDL_LOG_PRIORITY_ERROR, Message);
   end SDL_LogError;

   procedure SDL_LogCritical (Category : C_Int; Message : String) is
   begin
      Log_With_Priority (Category, SDL_LOG_PRIORITY_CRITICAL, Message);
   end SDL_LogCritical;

   procedure SDL_LogMessage
     (Category : C_Int; Priority : SDL_LogPriority; Message : String)
   is
   begin
      Log_With_Priority (Category, Priority, Message);
   end SDL_LogMessage;

end Adasdl3.Log;
