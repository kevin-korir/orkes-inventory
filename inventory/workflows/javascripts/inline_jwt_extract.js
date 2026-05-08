(function() {
  try {
    // Step 1: Get the raw string
    var raw = $.persons.jwt;

    // Step 2: Parse it as JSON (it's a stringified object)
    var parsed = JSON.parse(raw);

    // Step 3: Extract the JWT
    var token = parsed.persons._secrets.jwt;

    // Optional: Validate or clean with regex (in case there's extra chars)
    var match = token.match(/ey[A-Za-z0-9\-_\.]+/);
    if (match) {
      token = match[0];
    }

    return { token: token };
  } catch (e) {
    return { error: e.toString() };
  }
})();
