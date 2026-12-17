# CS2 Weapon Importer for Blender

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/lollpdesu)

The add-on is free. If you want to support it, you can buy me a coffee on Ko-fi.

A Blender add-on that imports Counter-Strike 2 weapon models straight from your CS2 install. Each weapon comes with its default materials, and you can add the StatTrak module with your kill count, a name tag with your text and the weapon's armature. It covers 34 guns, each as the CS2 or the legacy model, and 22 knives.

## Install

Download `cs2_weapon_importer.zip` from the [latest release](https://github.com/lollpdesu/cs2-weapon-importer-blender/releases/latest). In Blender 4.2 or newer, open **Edit > Preferences > Add-ons**, click the **⌄** menu in the top right, choose **Install from Disk…** and pick the zip.

Restart Blender before installing an update. Windows keeps the add-on's helper library (`pylib.pyd`) locked while it is loaded.

The add-on finds the CS2 folder through Steam. If that fails, set it in the add-on preferences: it is the folder that contains `game/csgo/pak01_dir.vpk`.

Tested on Windows with Blender 5.3. The helper library is included for Linux and macOS, but those platforms are untested.

To build the zip yourself: `blender --command extension build --source-dir cs2_weapon_importer`.

## Spawning a weapon

Open **3D Viewport > Sidebar (N) > CS2 Weapons** and click **Spawn Weapon**. The popup has:

* **Category**: Pistols, SMGs, Rifles, Heavy or Knives.
* The weapon grid, with the game's inventory icons. Click the large icon to open it.
* **CS2 / Legacy**: which of the weapon's two models to import. Legacy finishes use the legacy model. Knives have one model each, so the choice is hidden for them.
* **StatTrak** and the kill count.
* **Name Tag** and its text, up to 20 characters.
* **Armature**.

Click **OK**. The weapon is placed at the 3D cursor, in a new collection named after it. Size and orientation match Source 2 Viewer's glTF export: metres, barrel along −Y.

The first import of a weapon takes a few seconds while its textures are decoded. Later imports of the same weapon take under a second.

## Materials

Each material is built from the weapon's compiled material in the game files:

* **Base Color** from `g_tColor`. When the game has a substrate color texture for the weapon (`*_substrate_color`), that is used instead. This affects the AWP, G3SG1, Glock-18 and SCAR-20 on CS2 models, the AUG, M249 and Negev through their composite inputs, and some legacy models that use it by default. **Use Substrate Color** in the preferences turns it off.
* **Roughness** and **Metallic** from the red and green channels of `g_tMetalness`.
* **Normal** from `g_tNormal`. The game stores normal maps hemi-octahedral; the add-on decodes them into regular normal maps.

Every import gets its own materials, so you can change one weapon without touching another.

The decoded textures are saved as PNG files in the add-on's user folder and loaded from there. Before moving a .blend to another computer, use **File > External Data > Pack Resources**.

## StatTrak

On guns, the StatTrak module sits where the game puts it on the chosen model, with its orange display. Leading zeros are shown dimmed, as in the game: 1337 reads as `001337`.

Knives use the game's knife module: the number is scratched into the blade, without leading zeros. On some knives it is on the side facing away from the inventory view.

To change the count later, select the StatTrak object; a **Kills** field appears in the CS2 Weapons panel. The number is the **Kills** input of the *CS2 StatTrak Digits* node in the display material.

## Name tag

The name tag is placed where the game puts it, on guns and knives. The text is drawn the way the game's composite material does it: Arial Narrow, light grey, at the top left of the plate. Without Arial Narrow, the add-on uses Liberation Sans Narrow, which has the same widths, or Arial narrowed to match. Text longer than the plate is narrowed to fit.

To change the text later, select the name tag; a **Name Tag** field appears in the CS2 Weapons panel. The text image is packed into the .blend.

## Armature

With **Armature** on, the import adds the weapon's skeleton as an armature object named after the weapon, for example *AK-47 Armature*, with every bone in its rest position. The weapon mesh is its child, with one vertex group per bone and an Armature modifier, so posing a bone moves that part: the bolt, magazine and trigger of a gun, the R8's cylinder and bullets, the M249 and Negev ammo belts, or the blade and handles of a Butterfly Knife. Most weapons are skinned rigidly, one bone per vertex; the sling of the MAC-10's CS2 model keeps its blended weights.

The StatTrak module and the name tag are parented to the bone their attachment point uses in the game, so they follow it. On the Butterfly Knife the StatTrak moves with the blade.

Bones point along their Source X axis. Their length only sets their size in the viewport.

## Stickers

Imported weapons work with the [CS2 Weapon Sticker Shader](https://github.com/lollpdesu/cs2-weapon-sticker-blender) add-on. The weapon object stores its weapon and model (`cs2_weapon`, `cs2_legacy_model`), and the mesh keeps both UV maps (`TEXCOORD_0` and `TEXCOORD_1`), which the sticker slots use.

## Credits

* Reading the game files uses part of **[SourceIO](https://github.com/REDxEYE/SourceIO)** by REDxEYE (MIT License, see `cs2_weapon_importer/sourceio/LICENSE`): its native helper library (VPK reader, BCn texture decoding, LZ4/Zstd, meshoptimizer decoding) and its binary KeyValues3 reader.
* File layouts follow **[ValveResourceFormat / Source 2 Viewer](https://github.com/ValveResourceFormat/ValveResourceFormat)** (MIT License).
* Not affiliated with or endorsed by Valve. Counter-Strike and CS2 are trademarks of Valve Corporation. The add-on reads your own game install and contains no game files.

## License

MIT, see [LICENSE](LICENSE). The bundled SourceIO subset in `cs2_weapon_importer/sourceio/` is MIT licensed by REDxEYE, see its own LICENSE file.
