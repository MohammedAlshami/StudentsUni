// Only these namespaces are sent to the browser. Add a namespace here when a
// client component starts using it, or its text will be missing at runtime.
const CLIENT_NAMESPACES = [
  "nav",
  "filters",
  "common",
  "levels",
  "contact",
  "programsExplorer",
  "programPage",
  "programsPage",
  "languageCentresPage",
] as const;

type Messages = Record<string, unknown>;

export function pickClientMessages(messages: Messages): Messages {
  const picked: Messages = Object.fromEntries(CLIENT_NAMESPACES.map((name) => [name, messages[name]]));
  // Programme descriptions are only rendered on the server and are large.
  const { descriptions: _descriptions, ...programPage } = picked.programPage as Messages;
  picked.programPage = programPage;
  picked.home = { englishInstitutes: (messages.home as Messages).englishInstitutes };
  return picked;
}
