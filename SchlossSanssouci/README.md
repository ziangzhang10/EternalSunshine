# Schloss Sanssouci

First-pass Blender model of Sanssouci Palace, intended for continued iteration.
The model uses approximate metre-scale dimensions and a simplified room layout;
it is a study model, not a measured survey or conservation-grade reconstruction.

The long palace is arranged east-west. The garden facade is south; the Court of
Honour and its semicircular colonnade are north. The roof can be toggled in the
`Palace shell` collection. Interior room labels are included in the floor-plan
preview.

## Generate

From the EternalSunshine project root:

```text
blender --background --python SchlossSanssouci/generate_sanssouci.py
```

The script writes:

- `schloss_sanssouci.blend` — editable Blender scene
- `schloss_sanssouci_preview.png` — garden-side exterior view
- `schloss_sanssouci_floorplan.png` — roof-free annotated plan view

## Source references

- [Interiors of Sanssouci Palace](https://www.schloss-sanssouci.info/en/sanssouci-palace-interiors/) — room order, north/south orientation, and the published plan/elevations. Its plan caption credits the Building Office of Georg Wenzeslaus von Knobelsdorff, c. 1744/45, via the Prussian Palaces and Gardens Foundation publication.
- [Construction and Architecture of Sanssouci Palace](https://www.schloss-sanssouci.info/en/sanssouci-palace-construction-architecture/) — one-storey elongated form, fifteen-bay garden facade, central domed pavilion, semicircular Court of Honour, and later service-wing extensions.
- [Prussian Palaces and Gardens Foundation: Sanssouci Palace](https://www.spsg.de/en/palaces-gardens/object/sanssouci-palace/) — official site overview.

Room positions are adapted from the simplified published plan. The exact
dimensions, partition locations, fenestration, and service-wing geometry are
estimated and should be checked against measured drawings before precision work.
