package body Adasdl3.Rects is

   use type C_Int;
   use type C_Float;

   procedure RectToFRect
     (rect : access constant Adasdl3.Rect; frect : access Adasdl3.FRect)
   is
   begin
      frect.x := C_Float (rect.x);
      frect.y := C_Float (rect.y);
      frect.w := C_Float (rect.w);
      frect.h := C_Float (rect.h);
   end RectToFRect;

   function PointInRect
     (p : access constant Point; r : access constant Rect) return Bool
   is
   begin
      return Bool
        (p /= null and then r /= null
         and then p.x >= r.x and then p.x < r.x + r.w
         and then p.y >= r.y and then p.y < r.y + r.h);
   end PointInRect;

   function RectEmpty (r : access constant Rect) return Bool is
   begin
      return Bool (r = null or else r.w <= 0 or else r.h <= 0);
   end RectEmpty;

   function RectsEqual
     (a : access constant Rect; b : access constant Rect) return Bool
   is
   begin
      return Bool
        (a /= null and then b /= null
         and then a.x = b.x and then a.y = b.y
         and then a.w = b.w and then a.h = b.h);
   end RectsEqual;

   function PointInRectFloat
     (p : access constant FPoint; r : access constant FRect) return Bool
   is
   begin
      return Bool
        (p /= null and then r /= null
         and then p.x >= r.x and then p.x <= r.x + r.w
         and then p.y >= r.y and then p.y <= r.y + r.h);
   end PointInRectFloat;

   function RectEmptyFloat (r : access constant FRect) return Bool is
   begin
      return Bool (r = null or else r.w < 0.0 or else r.h < 0.0);
   end RectEmptyFloat;

   function RectsEqualEpsilon
     (a : access constant FRect; b : access constant FRect;
      epsilon : C_Float) return Bool
   is
   begin
      return Bool
        (a /= null and then b /= null
         and then (a = b
                   or else (abs (a.x - b.x) <= epsilon
                            and then abs (a.y - b.y) <= epsilon
                            and then abs (a.w - b.w) <= epsilon
                            and then abs (a.h - b.h) <= epsilon)));
   end RectsEqualEpsilon;

   function RectsEqualFloat
     (a : access constant FRect; b : access constant FRect) return Bool
   is
   begin
      return RectsEqualEpsilon (a, b, 1.1920928955078125e-07);
   end RectsEqualFloat;

end Adasdl3.Rects;
