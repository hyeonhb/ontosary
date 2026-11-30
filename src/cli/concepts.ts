import path from 'node:path';
import { discoverConcepts, contextCounts, defaultLimits } from '../core/fca.js';
import type { Reference, ScanResult } from '../core/model.js';

export function concepts(scan: ScanResult, files: string[], ids: string[], cap?: string) {
  const maxConcepts = cap === undefined ? defaultLimits.maxConcepts : Number(cap);
  if (!Number.isSafeInteger(maxConcepts) || maxConcepts < 1 || maxConcepts > defaultLimits.maxConcepts)
    throw new Error(`--max-concepts must be an integer from 1 to ${defaultLimits.maxConcepts}`);
  if (!files.length && !ids.length) return discoverConcepts(scan, { maxConcepts });

  const selectedFiles = new Set(files.map(file => path.posix.normalize(file)));
  const selectedIds = new Set(ids);
  const functions = scan.functions.filter(fn => selectedFiles.has(fn.evidence.file) || selectedIds.has(fn.id));
  const matchedFiles = new Set(functions.map(fn => fn.evidence.file));
  const matchedIds = new Set(functions.map(fn => fn.id));
  for (const file of selectedFiles) {
    if (!matchedFiles.has(file)) throw new Error(`No scanned functions in file '${file}'. Copy a project-relative functions[].evidence.file from scan.`);
  }
  for (const id of selectedIds) {
    if (!matchedIds.has(id)) throw new Error(`Unknown function ID '${id}'. Copy an exact functions[].id from scan (including offset and name).`);
  }

  const result = discoverConcepts({ ...scan, functions }, { maxConcepts });
  const declarations = new Map<string, Reference>();
  for (const fn of functions) {
    for (const ref of [...fn.referencedTypes, ...fn.properties]) declarations.set(ref.id, ref);
    for (const { normalization } of fn.conditions) {
      if (normalization.status === 'supported')
        for (const { declaration } of normalization.variables) declarations.set(declaration.id, declaration);
    }
  }
  return { ...result, scope: {
    counts: contextCounts(result.context),
    functions: functions.map(({ id, evidence }) => ({ id, evidence })),
    declarations: [...declarations.values()],
  } };
}
