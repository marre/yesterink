// SPDX-License-Identifier: AGPL-3.0-only
const node = document.getElementById("freshness");
if (node) {
  const parts = new Intl.DateTimeFormat("sv-SE", {timeZone:"Europe/Stockholm",year:"numeric",month:"2-digit",day:"2-digit"}).formatToParts(new Date());
  const get = type => parts.find(p => p.type === type).value;
  node.hidden = node.dataset.date === [get("year"),get("month"),get("day")].join("-");
}
