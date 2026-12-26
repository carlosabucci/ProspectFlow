import type { Meta, StoryObj } from '@storybook/react-vite';
import { Button, DataTable, EmptyState, Input, PageHeader, Select, Toast } from '../index.ts';

function Preview({ dark }: { dark: boolean }) {
  return (
    <main
      data-ui-theme={dark ? 'dark' : undefined}
      style={{
        background: 'var(--ui-bg)',
        color: 'var(--ui-ink)',
        minHeight: '90vh',
        padding: 24,
        fontFamily: 'var(--ui-font)',
      }}
    >
      <PageHeader
        title="Workspace example"
        subtitle="Controls and the table use caller-provided copy."
      />
      <div style={{ display: 'grid', gap: 12, maxWidth: 480 }}>
        <label htmlFor="name">Name</label>
        <Input id="name" defaultValue="Example" />
        <label htmlFor="state">Status</label>
        <Select id="state">
          <option>Ready</option>
        </Select>
        <Button>Save</Button>
        <DataTable
          label="Examples"
          headers={['Name', 'Status']}
          rows={[{ key: 'one', cells: ['First sample', 'Ready'] }]}
        />
        <Toast>Changes saved.</Toast>
        <EmptyState title="Nothing else" />
      </div>
    </main>
  );
}

const meta = { title: 'UI Kit/Controls', component: Preview } satisfies Meta<typeof Preview>;
export default meta;
export const Light: StoryObj<typeof meta> = { args: { dark: false } };
export const Dark: StoryObj<typeof meta> = { args: { dark: true } };
