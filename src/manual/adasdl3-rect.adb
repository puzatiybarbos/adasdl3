package body Adasdl3.Rect is

   use type C_Int;
   use type C_Float;

   procedure SDL_RectToFRect
     (rect : access constant SDL_Rect; frect : access SDL_FRect)
   is
   begin
      frect.x := C_Float (rect.x);
      frect.y := C_Float (rect.y);
      frect.w := C_Float (rect.w);
      frect.h := C_Float (rect.h);
   end SDL_RectToFRect;

   function SDL_PointInRect
     (p : access constant SDL_Point; r : access constant SDL_Rect) return Bool
   is
   begin
      return Bool
        (p /= null and then r /= null
         and then p.x >= r.x and then p.x < r.x + r.w
         and then p.y >= r.y and then p.y < r.y + r.h);
   end SDL_PointInRect;

   function SDL_RectEmpty (r : access constant SDL_Rect) return Bool is
   begin
      return Bool (r = null or else r.w <= 0 or else r.h <= 0);
   end SDL_RectEmpty;

   function SDL_RectsEqual
     (a : access constant SDL_Rect; b : access constant SDL_Rect) return Bool
   is
   begin
      return Bool
        (a /= null and then b /= null
         and then a.x = b.x and then a.y = b.y
         and then a.w = b.w and then a.h = b.h);
   end SDL_RectsEqual;

   function SDL_PointInRectFloat
     (p : access constant SDL_FPoint; r : access constant SDL_FRect) return Bool
   is
   begin
      return Bool
        (p /= null and then r /= null
         and then p.x >= r.x and then p.x <= r.x + r.w
         and then p.y >= r.y and then p.y <= r.y + r.h);
   end SDL_PointInRectFloat;

   function SDL_RectEmptyFloat (r : access constant SDL_FRect) return Bool is
   begin
      return Bool (r = null or else r.w < 0.0 or else r.h < 0.0);
   end SDL_RectEmptyFloat;

   function SDL_RectsEqualEpsilon
     (a : access constant SDL_FRect; b : access constant SDL_FRect;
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
   end SDL_RectsEqualEpsilon;

   function SDL_RectsEqualFloat
     (a : access constant SDL_FRect; b : access constant SDL_FRect) return Bool
   is
   begin
      return SDL_RectsEqualEpsilon (a, b, 1.1920928955078125e-07);
   end SDL_RectsEqualFloat;

end Adasdl3.Rect;
