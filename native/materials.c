// LoadMaterials returns an array. UnloadMaterial releases just one element.
#ifndef RAYLIB_H
#include "material_types.h"
#endif

extern void UnloadMaterial(Material material);
extern void MemFree(void *ptr);

Material rbb_material_at(Material *materials, int count, int index) {
    if (!materials || index < 0 || index >= count) return (Material){0};
    return materials[index];
}

void rbb_unload_materials(Material *materials, int count) {
    if (!materials) return;
    for (int i = 0; i < count; ++i) UnloadMaterial(materials[i]);
    MemFree(materials);
}
