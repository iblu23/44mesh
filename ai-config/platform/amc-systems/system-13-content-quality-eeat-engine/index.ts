export { enforce, metadata, validate } from './rules';

export async function loadSystemModule() {
  return import('./rules');
}
