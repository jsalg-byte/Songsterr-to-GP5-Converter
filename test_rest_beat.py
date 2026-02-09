import guitarpro
import io

def test():
    s = guitarpro.Song()
    s.tracks = []
    s.measureHeaders = []
    
    # Header
    h = guitarpro.MeasureHeader()
    h.number = 1
    h.start = 960
    s.measureHeaders.append(h)
    
    # Track
    t = guitarpro.Track(s)
    t.number = 1
    s.tracks.append(t)
    
    # Measure
    m = guitarpro.Measure(t, h)
    t.measures.append(m)
    
    # Voice 0
    v = m.voices[0]
    
    # Beat (Rest)
    b = guitarpro.Beat(v)
    b.duration = guitarpro.Duration(value=1) # Whole
    b.status = guitarpro.BeatStatus.normal
    # No notes
    n = guitarpro.Note(b)
    n.value = 50
    n.string = 1
    b.notes.append(n)
    v.beats.append(b)
    
    # Write
    print(f"Headers: {len(s.measureHeaders)}")
    print(f"Writing {len(v.beats)} beats")
    out = io.BytesIO()
    guitarpro.write(s, out, version=(5, 1, 0))
    data = out.getvalue()
    print(f"Written {len(data)} bytes")
    
    # Read
    s2 = guitarpro.parse(io.BytesIO(data))
    print("Read success")
    print(f"Tracks: {len(s2.tracks)}")
    for i, m in enumerate(s2.tracks[0].measures):
        print(f"Measure {i}: {len(m.voices[0].beats)} beats")

if __name__ == "__main__":
    test()
