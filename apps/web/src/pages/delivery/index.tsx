import { useState } from 'react';
import type { Locale } from '@prospectflow/i18n';
import { Outreach } from '@prospectflow/outreach';
import { Conversations } from '@prospectflow/conversations';
import type { ConversationOptions } from '@prospectflow/conversations';

export function DeliveryPage({ locale, readOnly }: { locale: Locale; readOnly: boolean }) {
  const [options, setOptions] = useState<ConversationOptions>({
    active: false,
    model: 'llama3',
    interval: 30,
    pause: 5,
  });
  return (
    <Outreach locale={locale} readOnly={readOnly} config={options}>
      <Conversations locale={locale} readOnly={readOnly} value={options} onChange={setOptions} />
    </Outreach>
  );
}
