/*
 * AdaSdl3 C support shim.
 *
 * Ada cannot declare C variadic subprograms, so a couple of tiny fixed-string
 * wrappers are provided for the formatting entry points that SDL exports.
 * Prototypes are declared locally to keep this file independent of SDL's
 * header installation path; the ABI matches SDL3's public headers.
 */

#include <stdbool.h>

extern bool SDL_SetError(const char *fmt, ...);
extern void SDL_LogMessage(int category, int priority, const char *fmt, ...);

bool adasdl3_set_error_message(const char *message)
{
    return SDL_SetError("%s", message ? message : "");
}

void adasdl3_log_message(int category, int priority, const char *message)
{
    SDL_LogMessage(category, priority, "%s", message ? message : "");
}
