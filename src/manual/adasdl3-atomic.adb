package body Adasdl3.Atomic is

   use type C_Int;

   function AtomicIncRef (a : access AtomicInt) return C_Int is
   begin
      return AddAtomicInt (a, 1);
   end AtomicIncRef;

   function AtomicDecRef (a : access AtomicInt) return Bool is
   begin
      return Bool (AddAtomicInt (a, -1) = 1);
   end AtomicDecRef;

end Adasdl3.Atomic;
