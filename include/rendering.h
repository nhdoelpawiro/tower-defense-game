#if !defined(__RENDERING_SUBSYSTEM_H__)
#define __RENDERING_SUBSYSTEM_H__
#include <stdint.h>

void initRenderer();
void renderQuad(uint32_t x, uint32_t y, uint32_t width, uint32_t height, uint32_t rgba);

#endif // __RENDERING_SUBSYSTEM_H__
