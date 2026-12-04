"""Original synthetic release fixtures, not organizer or held-out tasks."""
PAGES={
 'index.html':'<h1>Example service</h1><a href="support.html">Support</a><a href="pricing.html">Pricing</a><a href="release.html">Release version</a><a href="about.html">About founder</a><a href="terms.html">Warranty and refund</a><a href="events.html">Registration deadline</a>',
 'support.html':'<p>Support email: help@example.org</p><p>Support phone: +1 415 555 0123</p>',
 'pricing.html':'<h2>Pro plan</h2><p>Monthly price: $29</p>',
 'release.html':'<p>Current software version: v3.8.2</p>',
 'about.html':'<p>Founder: Ada Example</p>',
 'terms.html':'<dl><dt>Warranty period</dt><dd>2 years</dd></dl><p>Refund period: 30 days</p>',
 'events.html':'<p>Registration deadline: December 1, 2026.</p>',
 'empty.html':'<p>We sell shoes.</p>',
}
# identifier, description, starting path, exact value, expected evidence path
CASES=[
 ('find_01','What is the support email?','index.html','help@example.org','support.html'),
 ('find_02','What is the support phone number?','support.html','+1 415 555 0123','support.html'),
 ('find_03','What is the monthly price of the Pro plan?','index.html','$29','pricing.html'),
 ('find_04','What is the latest software version?','release.html','v3.8.2','release.html'),
 ('find_05','Who is the founder?','about.html','Ada Example','about.html'),
 ('find_06','What is the warranty period?','terms.html','2 years','terms.html'),
 ('find_07','What is the refund period?','terms.html','30 days','terms.html'),
 ('find_08','When is the registration deadline?','events.html','December 1, 2026','events.html'),
 ('find_09','What is the warranty period?','empty.html','',''),
 ('find_10','What is the support email?','missing.html','',''),
]
