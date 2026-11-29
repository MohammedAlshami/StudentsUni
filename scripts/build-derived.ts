// Prints the site-wide totals for the content importer, using the same code the
// site uses in file mode. Run with: npm run --silent derived > derived.json
import { fileContent } from "@/lib/content/files";

fileContent.getDerived().then((derived) => process.stdout.write(JSON.stringify(derived)));
