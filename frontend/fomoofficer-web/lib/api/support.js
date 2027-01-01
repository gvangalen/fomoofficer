import { fetchAuth } from '@/lib/api/auth';
import { createSupportApi } from '@/lib/supportInbox.mjs';
export const supportApi = createSupportApi(fetchAuth);
