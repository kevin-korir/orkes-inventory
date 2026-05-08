(function () {
  var email = $.email || "";
  var parts = email.split("@");
  if (parts.length !== 2) {
    return { primaryEmail: email };
  }
  var local = parts[0];
  var domain = parts[1];

  var match = local.match(/^(.*?)(\d+)$/);
  var newLocal;
  if (match) {
    var base = match[1];
    var num = parseInt(match[2], 10) + 1;
    newLocal = base + num;
  } else {
    newLocal = local + "1";
  }

  return { primaryEmail: newLocal + "@" + domain };
})();
