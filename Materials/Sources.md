# AquaFin material sources

The walkthrough embeds the same interior maps used by the USD stage. Keep this folder beside the USDA. The USDZ contains its own copies.

The Tide maps use a locally generated field of directional waves in Isaac Sim. The web view computes moving ripples in its water shader. Both use the same Shelf map for water depth, Strand and Verdure textures for sand and turf, and Statuario textures for polished white marble. Run `make_coast.py` with NumPy and Pillow to rebuild Shelf, Strand, Verdure and Statuario.

Surface colors are calibrated to individual finishes, with normal and roughness maps stored in linear space. Scale and tint are specified in the generator. The environment is used for specular illumination, with modeled rooms and windows remaining visible.

## Sources

[Poly Haven](https://polyhaven.com/license) and [ambientCG](https://docs.ambientcg.com/license/) release these assets under CC0.

- [Calacatta](https://ambientcg.com/view?id=Marble021) from ambientCG
- [Emperador](https://ambientcg.com/view?id=Marble012) from ambientCG
- [Travertine](https://ambientcg.com/view?id=Marble026) from ambientCG
- [Oak](https://polyhaven.com/a/oak_veneer_01) from Jenelle van Heerden
- [Walnut](https://polyhaven.com/a/natural_walnut_veneer) from Jenelle van Heerden
- [Broadcloth](https://polyhaven.com/a/cotton_jersey) from colormass and Rico Cilliers
- [Linen](https://polyhaven.com/a/rough_linen) from colormass and Rico Cilliers
- [Herringbone](https://polyhaven.com/a/poly_wool_herringbone) from colormass and Rico Cilliers
- [Velour](https://polyhaven.com/a/velour_velvet) from colormass and Rico Cilliers
- [Hide](https://polyhaven.com/a/leather_white) from Rob Tuytel
- [Plaster](https://polyhaven.com/a/white_plaster_02) from Rob Tuytel
- [Relax Inn Seaview Suite](https://polyhaven.com/a/relax_inn_seaview_suite) from Poly Haven
