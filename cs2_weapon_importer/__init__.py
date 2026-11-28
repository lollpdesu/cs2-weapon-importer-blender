"""CS2 Weapon Importer: spawn CS2 weapon models (CS2 or legacy) straight from the game files, with their
default materials, an optional StatTrak module showing your kill count and an optional name tag."""

import bpy
import bpy.utils.previews
from bpy.props import BoolProperty, EnumProperty, IntProperty, PointerProperty, StringProperty
from bpy.types import AddonPreferences, Operator, Panel, PropertyGroup

from . import cs2data as cd
from . import weapons as ws

ADDON_ID = __package__


# ====================================================================== preferences

def prefs(context=None):
    context = context or bpy.context
    addon = context.preferences.addons.get(ADDON_ID)
    return addon.preferences if addon else None


def cs2_root(context=None):
    p = prefs(context)
    if p is None:
        return ""
    if not p.cs2_path:
        found = cd.find_cs2_install()
        if found:
            p.cs2_path = found
    return p.cs2_path


def open_game(context=None):
    return cd.Game.open(cs2_root(context))


class CS2W_OT_detect_cs2(Operator):
    bl_idname = "cs2weapon.detect_cs2"
    bl_label = "Find CS2"
    bl_description = "Look for Counter-Strike 2 in your Steam libraries"

    def execute(self, context):
        path = cd.find_cs2_install()
        if not path:
            self.report({'WARNING'}, "Counter-Strike 2 was not found in your Steam libraries. Set the folder manually.")
            return {'CANCELLED'}
        prefs(context).cs2_path = path
        self.report({'INFO'}, "Found CS2: " + path)
        return {'FINISHED'}


class CS2W_Preferences(AddonPreferences):
    bl_idname = ADDON_ID

    cs2_path: StringProperty(
        name="Counter-Strike 2 Folder", subtype='DIR_PATH',
        description="The CS2 install folder (the one that contains game/csgo/pak01_dir.vpk)",
    )
    prefer_substrate: BoolProperty(
        name="Use Substrate Color", default=True,
        description="Use the weapon's substrate color texture as the base color when the game has one, "
                    "instead of the default finish's color",
    )

    def draw(self, context):
        layout = self.layout
        row = layout.row(align=True)
        row.prop(self, "cs2_path")
        row.operator(CS2W_OT_detect_cs2.bl_idname, text="", icon='VIEWZOOM')
        if self.cs2_path:
            ok = cd.vpk_path_for(self.cs2_path) is not None
            layout.label(text="pak01_dir.vpk found" if ok else "pak01_dir.vpk not found in this folder",
                         icon='CHECKMARK' if ok else 'ERROR')
        layout.prop(self, "prefer_substrate")


# ====================================================================== weapon icons

_PREVIEWS = {"coll": None, "loaded": False}
_ITEMS = {}          # keeps the enum item strings alive (Blender requires it for dynamic enums)


def load_icons(context):
    """Inventory icons of every weapon (panorama images from the game), cached as PNG files."""
    if _PREVIEWS["loaded"]:
        return
    from . import textures as tx
    if _PREVIEWS["coll"] is None:
        _PREVIEWS["coll"] = bpy.utils.previews.new()
    coll = _PREVIEWS["coll"]
    game = open_game(context)
    for key in ws.WEAPONS:
        if key in coll:
            continue
        try:
            path = tx.icon_file(game, ws.icon_path(key))
        except Exception as e:
            print("CS2 weapon importer: no icon for", key, e)
            path = None
        if path:
            coll.load(key, path, 'IMAGE')
    _PREVIEWS["loaded"] = True
    _ITEMS.clear()


def _icon_id(key):
    coll = _PREVIEWS["coll"]
    if coll is not None and key in coll:
        return coll[key].icon_id
    return 0


def _weapon_items(self, context):
    cat = getattr(self, "category", "RIFLES") or "RIFLES"
    items = _ITEMS.get(cat)
    if items is None:
        items = [(k, ws.display(k), ws.display(k), _icon_id(k), i) for i, k in enumerate(ws.in_category(cat))]
        if _PREVIEWS["loaded"]:
            _ITEMS[cat] = items
    return items


def _category_update(self, context):
    keys = ws.in_category(self.category)
    if keys:
        self.weapon = keys[0]


# ====================================================================== spawn operator

class CS2W_OT_spawn_weapon(Operator):
    bl_idname = "cs2weapon.spawn_weapon"
    bl_label = "Spawn Weapon"
    bl_description = "Import a CS2 weapon model from the game files"
    bl_options = {'REGISTER', 'UNDO'}

    category: EnumProperty(name="Category", items=ws.CATEGORIES, default="RIFLES", update=_category_update)
    weapon: EnumProperty(name="Weapon", items=_weapon_items)
    model: EnumProperty(
        name="Model",
        items=[('CS2', "CS2", "The current CS2 model"),
               ('LEGACY', "Legacy", "The legacy model (used by legacy finishes)")],
        default='CS2',
    )
    stattrak: BoolProperty(name="StatTrak", default=False, description="Add the StatTrak module")
    kills: IntProperty(name="Kills", default=0, min=0, max=999999,
                       description="The number shown on the StatTrak display")
    nametag: BoolProperty(name="Name Tag", default=False, description="Add a name tag")
    nametag_text: StringProperty(name="Name", default="", maxlen=20, description="The name tag's text")
    armature: BoolProperty(name="Armature", default=False,
                           description="Also import the weapon's armature: the mesh is weighted to its bones "
                                       "(bolt, magazine, trigger ...) and the StatTrak / name tag follow their bone")

    @classmethod
    def poll(cls, context):
        return context.mode == 'OBJECT'

    def invoke(self, context, event):
        if cd.vpk_path_for(cs2_root(context)) is None:
            self.report({'ERROR'}, "Counter-Strike 2 not found. Set its folder in the add-on preferences.")
            return {'CANCELLED'}
        try:
            load_icons(context)
        except Exception as e:
            self.report({'ERROR'}, "Could not read the CS2 game files: %s" % e)
            return {'CANCELLED'}
        if self.weapon not in ws.in_category(self.category):
            _category_update(self, context)
        try:
            return context.window_manager.invoke_props_dialog(self, width=360, title="Spawn Weapon",
                                                              confirm_text="OK")
        except TypeError:     # Blender < 4.1
            return context.window_manager.invoke_props_dialog(self, width=360)

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "category")
        layout.template_icon_view(self, "weapon", show_labels=True, scale=6.0, scale_popup=5.0)
        if self.weapon in ws.WEAPONS:
            layout.label(text=ws.display(self.weapon))
        if not (self.weapon in ws.WEAPONS and ws.is_knife(self.weapon)):
            layout.row().prop(self, "model", expand=True)      # knives have one model only
        row = layout.row(align=True)
        row.prop(self, "stattrak")
        sub = row.row(align=True)
        sub.enabled = self.stattrak
        sub.prop(self, "kills", text="")
        row = layout.row(align=True)
        row.prop(self, "nametag")
        sub = row.row(align=True)
        sub.enabled = self.nametag
        sub.prop(self, "nametag_text", text="")
        layout.prop(self, "armature", toggle=True, icon='ARMATURE_DATA')

    def execute(self, context):
        from . import importer
        if self.weapon not in ws.WEAPONS:
            self.report({'ERROR'}, "Pick a weapon")
            return {'CANCELLED'}
        p = prefs(context)
        try:
            game = open_game(context)
            importer.import_weapon(
                context, game, self.weapon, legacy=(self.model == 'LEGACY'),
                stattrak=self.stattrak, kills=self.kills,
                nametag=self.nametag, text=self.nametag_text,
                prefer_substrate=p.prefer_substrate if p else True,
                armature=self.armature)
        except Exception as e:
            import traceback
            traceback.print_exc()
            self.report({'ERROR'}, "Import failed: %s" % e)
            return {'CANCELLED'}
        return {'FINISHED'}


# ====================================================================== StatTrak / name tag settings

def _kills_update(self, context):
    from . import materials as mats
    obj = self.id_data
    for slot in obj.material_slots:
        if slot.material is not None and slot.material.get("cs2_stattrak"):
            mats.set_kills(slot.material, self.kills)


def _text_update(self, context):
    from . import materials as mats
    obj = self.id_data
    for slot in obj.material_slots:
        if slot.material is not None and slot.material.get("cs2_nametag"):
            mats.set_nametag_text(slot.material, self.text)


class CS2W_ModuleProps(PropertyGroup):
    kind: EnumProperty(items=[('NONE', "None", ""), ('STATTRAK', "StatTrak", ""), ('NAMETAG', "Name Tag", "")],
                       default='NONE')
    kills: IntProperty(name="Kills", min=0, max=999999, update=_kills_update,
                       description="The number shown on the StatTrak display")
    text: StringProperty(name="Name Tag", maxlen=20, update=_text_update, description="The name tag's text")


# ====================================================================== panel

class CS2W_PT_panel(Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "CS2 Weapons"
    bl_label = "CS2 Weapons"

    def draw(self, context):
        layout = self.layout
        p = prefs(context)
        if not cd.vpk_path_for(p.cs2_path if p else ""):
            col = layout.column()
            col.label(text="Counter-Strike 2 not found", icon='ERROR')
            if p is not None:
                row = col.row(align=True)
                row.prop(p, "cs2_path", text="")
                row.operator(CS2W_OT_detect_cs2.bl_idname, text="", icon='VIEWZOOM')
            return
        layout.operator(CS2W_OT_spawn_weapon.bl_idname, icon='IMPORT')
        obj = context.active_object
        mod = getattr(obj, "cs2_module", None) if obj else None
        if mod is not None and mod.kind == 'STATTRAK':
            layout.prop(mod, "kills")
        elif mod is not None and mod.kind == 'NAMETAG':
            layout.prop(mod, "text")


# ====================================================================== register

classes = (
    CS2W_OT_detect_cs2,
    CS2W_Preferences,
    CS2W_OT_spawn_weapon,
    CS2W_ModuleProps,
    CS2W_PT_panel,
)


def _auto_detect():
    try:
        p = prefs()
        if p is not None and not p.cs2_path:
            found = cd.find_cs2_install()
            if found:
                p.cs2_path = found
    except Exception as e:
        print("CS2 weapon importer: auto-detect failed:", e)
    return None


def register():
    for c in classes:
        bpy.utils.register_class(c)
    bpy.types.Object.cs2_module = PointerProperty(type=CS2W_ModuleProps)
    bpy.app.timers.register(_auto_detect, first_interval=1.0)


def unregister():
    if bpy.app.timers.is_registered(_auto_detect):
        bpy.app.timers.unregister(_auto_detect)
    del bpy.types.Object.cs2_module
    for c in reversed(classes):
        bpy.utils.unregister_class(c)
    if _PREVIEWS["coll"] is not None:
        bpy.utils.previews.remove(_PREVIEWS["coll"])
        _PREVIEWS["coll"] = None
    _PREVIEWS["loaded"] = False
    _ITEMS.clear()
