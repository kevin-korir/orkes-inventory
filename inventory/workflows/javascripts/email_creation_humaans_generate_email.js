(function () {
  var firstname = $.firstname || "";
  var lastname = $.lastname || "";
  var employmentType = $.employment_type || "";
  var preferredname = $.preferredname || "";

  var first = (preferredname || firstname).toLowerCase().replace(/[^a-z]/g, "");
  var last = lastname.toLowerCase().replace(/[^a-z]/g, "");

  var domain = employmentType === "contractor" ? "@contractors.cloudfactory.com" : "@cloudfactory.com";

  var primaryEmail = first + "." + last + domain;

  return { primaryEmail: primaryEmail };
})();
