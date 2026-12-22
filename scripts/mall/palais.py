"""Reuse the edited sign geometry. No external fonts or photographed textures."""
def install_palais():
    entry = ob('PALAIS ROYAL', site).users_collection[0]
    roof_obj = ob('Palais Royal • roof below court', site)
    terrace = roof_obj.users_collection[0]
    south = ob('Palais Royal • header', court).users_collection[0]
    for obj in list(entry.objects) + list(south.objects):
        if obj.name.startswith('PALAIS ROYAL'):
            drop(obj)
    drop(roof_obj)
    destinations = {
        'PALAIS ROYAL • interior halo': south,
        'PALAIS ROYAL • interior channel': south,
        'Palais Royal • fascia seams': entry,
        'PALAIS ROYAL • channel returns': entry,
        'Sign_PALAIS ROYAL • faces': entry,
        'Palais Royal • roof below court': terrace,
    }
    existing = {mat.name: mat for mat in b.data.materials}
    with b.data.libraries.load(str(ROOT/'model'/'Palais Royal.blend'),
                               link=False, relative=True) as (available, load):
        assert set(available.objects) == set(destinations)
        assert not available.images and not available.sounds and not available.movieclips
        load.objects = list(destinations)
    duplicates = set()
    for obj in load.objects:
        obj.use_fake_user = False
        destinations[obj.name].objects.link(obj)
        for slot in obj.material_slots:
            mat = slot.material
            source, dot, number = mat.name.rpartition('.')
            if dot and number.isdecimal() and source in existing:
                slot.material = existing[source]
                duplicates.add(mat)
    for mat in duplicates:
        if not mat.users:
            b.data.materials.remove(mat)

install_palais()
