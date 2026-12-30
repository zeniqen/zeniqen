"""Derive an SVG silk trail from the same weekly totals as the heatmap."""


def silk(days, offset):
    weeks = {}
    for i, day in enumerate(days):
        week, row = divmod(i + offset, 7)
        weeks.setdefault(week, []).append((day["contributionCount"], row))
    totals = {w: sum(n for n, _ in rows) for w, rows in weeks.items()}
    peak = max(totals, key=totals.get)
    last = max(weeks)
    anchors = {}
    for w in weeks:
        if totals[w]:
            window = w * 6 // (last + 1)
            if window not in anchors or totals[w] > totals[anchors[window]]:
                anchors[window] = w

    # Each stop is directly above the strongest day in that window.
    points = {0: 76, last: 76}
    markers = []
    for w in anchors.values():
        points[w] = 77 - round(15 * totals[w] / totals[peak])
        x = 34 + 18 * w
        y = 108 + 18 * max(weeks[w])[1]
        arrival = 18 * w / last
        markers.append(f'''<g transform="translate({x} {y})">
<g class="signal" style="animation-delay:{arrival:.4f}s">
<path d="M0 {points[w]-y} Q-9 {92-y} -9 {100-y} V-4" opacity=".55"/>
<rect x="-9" y="-9" width="18" height="18" rx="5"/>
</g></g>''')
        if w == peak:
            markers.append(f'''<g transform="translate({x} {y})">
<circle class="ripple" r="12" style="animation-delay:{arrival:.4f}s"/></g>''')

    # Sample each quadratic for the spider and draw its exact curve in the trail.
    stops = sorted(points)
    path = f'M34 {points[0]}'
    web = []
    frames = []
    for a, b in zip(stops, stops[1:]):
        mid = (points[a] + points[b]) / 2 + min(15, b-a)
        path += f' Q{34+9*(a+b)} {mid} {34+18*b} {points[b]}'
        # Hang smaller strands below the main thread, clear of the grid.
        spans = max(1, round((b-a)/4))
        for k in range(spans):
            t = k / spans
            x = 34 + 18 * (a + (b-a)*t)
            y = (1-t)**2 * points[a] + 2*(1-t)*t*mid + t*t*points[b]
            width = 18 * (b-a) / spans
            web.append(f'M{x:.2f} {y:.2f} L{x:.2f} 91 q{width/2:.2f} -9 {width:.2f} 0')
        for j in range(10):
            t = j / 10
            y = (1-t)**2 * points[a] + 2*(1-t)*t*mid + t*t*points[b]
            w = a + (b-a)*t
            frames.append(f'{100*18*w/last/22:.4f}%{{transform:translate({34+18*w:.2f}px,{y:.2f}px)}}')
    web.append(f'M{34+18*last} 91 V{points[last]}')
    frames.append(f'81.8182%,100%{{transform:translate({34+18*last}px,{points[last]}px)}}')
    return dict(web=" ".join(web), path=path, walk='\n'.join(frames), markers='\n'.join(markers),
                end=100-(34+18*last)/10, start=points[0])
