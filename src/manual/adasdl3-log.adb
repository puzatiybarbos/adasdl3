with Interfaces.C.Strings;

package body Adasdl3.Log is

   procedure C_Log_Message
     (Category : C_Int; Priority : C_Int; Message : C_String)
     with Import => True, Convention => C,
          External_Name => "adasdl3_log_message";

   procedure Log_With_Priority
     (Category : C_Int; Priority : LogPriority; Message : String)
   is
      C : C_String := Interfaces.C.Strings.New_String (Message);
   begin
      C_Log_Message (Category, C_Int (LogPriority'Enum_Rep (Priority)), C);
      Interfaces.C.Strings.Free (C);
   end Log_With_Priority;

   procedure Log (Message : String) is
   begin
      Log_With_Priority
        (C_Int (LogCategory'Enum_Rep (LOG_CATEGORY_APPLICATION)),
         LOG_PRIORITY_INFO, Message);
   end Log;

   procedure LogTrace (Category : C_Int; Message : String) is
   begin
      Log_With_Priority (Category, LOG_PRIORITY_TRACE, Message);
   end LogTrace;

   procedure LogVerbose (Category : C_Int; Message : String) is
   begin
      Log_With_Priority (Category, LOG_PRIORITY_VERBOSE, Message);
   end LogVerbose;

   procedure LogDebug (Category : C_Int; Message : String) is
   begin
      Log_With_Priority (Category, LOG_PRIORITY_DEBUG, Message);
   end LogDebug;

   procedure LogInfo (Category : C_Int; Message : String) is
   begin
      Log_With_Priority (Category, LOG_PRIORITY_INFO, Message);
   end LogInfo;

   procedure LogWarn (Category : C_Int; Message : String) is
   begin
      Log_With_Priority (Category, LOG_PRIORITY_WARN, Message);
   end LogWarn;

   procedure LogError (Category : C_Int; Message : String) is
   begin
      Log_With_Priority (Category, LOG_PRIORITY_ERROR, Message);
   end LogError;

   procedure LogCritical (Category : C_Int; Message : String) is
   begin
      Log_With_Priority (Category, LOG_PRIORITY_CRITICAL, Message);
   end LogCritical;

   procedure LogMessage
     (Category : C_Int; Priority : LogPriority; Message : String)
   is
   begin
      Log_With_Priority (Category, Priority, Message);
   end LogMessage;

end Adasdl3.Log;
