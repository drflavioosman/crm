<template>
  <div class="flex h-full flex-col gap-6 text-ink-gray-8">
    <!-- Header -->
    <div class="flex justify-between px-2 pt-2">
      <div class="flex gap-1 -ml-4 w-8/12">
        <Button
          variant="ghost"
          icon-left="chevron-left"
          :label="business.business_name || business.business_id"
          size="md"
          class="font-semibold text-xl !justify-start hover:bg-transparent !max-w-md"
          @click="emit('updateStep', 'list')"
        />
      </div>
      <div class="flex items-center space-x-2 w-4/12 justify-end">
        <Button
          :label="__('Sync accounts')"
          variant="outline"
          icon-left="refresh-cw"
          :loading="syncResource.loading"
          @click="syncAccounts"
        />
      </div>
    </div>

    <!-- Business info -->
    <div class="flex flex-col gap-4 px-2">
      <div class="grid grid-cols-2 gap-4">
        <FormControl
          type="text"
          v-model="bmName"
          :label="__('Business name')"
        />
        <FormControl
          type="text"
          :modelValue="business.business_id"
          disabled
          :label="__('Business ID')"
        />
        <FormControl type="text" v-model="timezone" :label="__('Timezone ID')" />
        <FormControl type="text" v-model="vertical" :label="__('Vertical')" />
      </div>
      <div class="flex gap-2">
        <Button
          :label="__('Rename BM')"
          variant="subtle"
          :loading="renameBmResource.loading"
          :disabled="bmName === (business.business_name || '')"
          @click="renameBM"
        />
        <Button
          :label="__('Save business info')"
          variant="subtle"
          :loading="updateInfoResource.loading"
          @click="saveInfo"
        />
      </div>
    </div>

    <!-- Ad accounts -->
    <div class="flex flex-col overflow-hidden px-2">
      <h3 class="text-lg font-semibold mb-2">{{ __('Ad accounts') }}</h3>

      <EmptyState
        v-if="!accounts.loading && !accounts.data?.length"
        name="ad accounts"
        description="No ad accounts synced yet. Click 'Sync accounts' to pull them from Facebook."
        icon="credit-card"
      />

      <div v-else class="flex flex-col overflow-hidden">
        <div class="flex items-center py-2 text-sm text-ink-gray-5">
          <div class="w-2/6">{{ __('Account') }}</div>
          <div class="w-1/6">{{ __('Status') }}</div>
          <div class="w-1/6">{{ __('Spent') }}</div>
          <div class="w-1/6">{{ __('Spend cap') }}</div>
          <div class="w-1/6">{{ __('Balance') }}</div>
        </div>
        <div class="h-px border-t border-outline-gray-modals" />
        <ul class="overflow-y-auto">
          <li
            v-for="acc in accounts.data"
            :key="acc.name"
            class="flex items-center py-3 px-1 hover:bg-surface-menu-bar rounded"
          >
            <div class="w-2/6 pr-2 truncate">
              <div class="font-medium text-ink-gray-7 truncate">
                {{ acc.account_name || acc.ad_account_id }}
              </div>
              <div class="text-xs text-ink-gray-5 truncate">
                {{ acc.ad_account_id }}
              </div>
            </div>
            <div class="w-1/6 text-ink-gray-6">
              {{ accountStatusLabel(acc.account_status) }}
            </div>
            <div class="w-1/6 text-ink-gray-6">
              {{ money(acc.amount_spent, acc.currency) }}
            </div>
            <div class="w-1/6 text-ink-gray-6">
              {{
                acc.spend_cap && acc.spend_cap !== '0'
                  ? money(acc.spend_cap, acc.currency)
                  : '—'
              }}
            </div>
            <div class="w-1/6 flex items-center justify-between">
              <span class="text-ink-gray-6">{{
                money(acc.balance, acc.currency)
              }}</span>
              <Dropdown
                :options="accountOptions(acc)"
                placement="right"
                :button="{ icon: 'more-horizontal', variant: 'ghost' }"
                @click.stop
              />
            </div>
          </li>
        </ul>
      </div>
    </div>

    <!-- Rename account dialog -->
    <Dialog v-model="showRename" :options="{ title: __('Rename ad account') }">
      <template #body-content>
        <FormControl
          type="text"
          v-model="renameValue"
          :label="__('Account name')"
        />
      </template>
      <template #actions>
        <Button
          variant="solid"
          class="w-full"
          :label="__('Save')"
          :loading="renameAccountResource.loading"
          @click="doRenameAccount"
        />
      </template>
    </Dialog>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import {
  Button,
  FormControl,
  Dialog,
  Dropdown,
  toast,
  createListResource,
  createResource,
} from 'frappe-ui'
import EmptyState from '../../ListViews/EmptyState.vue'

const props = defineProps({
  business: { type: Object, required: true },
})
const emit = defineEmits(['updateStep'])

const bmName = ref(props.business.business_name || '')
const timezone = ref(props.business.timezone || '')
const vertical = ref(props.business.vertical || '')

const showRename = ref(false)
const renameValue = ref('')
const renameTarget = ref(null)

const accounts = createListResource({
  type: 'list',
  doctype: 'Facebook Ad Account',
  cache: ['facebook_ad_accounts', props.business.business_id],
  fields: [
    'name',
    'ad_account_id',
    'account_name',
    'account_status',
    'currency',
    'amount_spent',
    'spend_cap',
    'balance',
  ],
  filters: { business: props.business.business_id },
  auto: true,
  orderBy: 'modified desc',
  pageLength: 100,
})

const syncResource = createResource({
  url: 'crm.facebook_ads.api.sync_business',
  onSuccess(d) {
    toast.success(__('Synced {0} ad account(s)', [d.count]))
    accounts.reload()
  },
  onError(e) {
    toast.error(e.messages?.[0] || __('Failed to sync accounts'))
  },
})
function syncAccounts() {
  syncResource.submit({ business_id: props.business.business_id })
}

const renameBmResource = createResource({
  url: 'crm.facebook_ads.api.rename_business',
  onSuccess() {
    toast.success(__('Business Manager renamed'))
  },
  onError(e) {
    toast.error(e.messages?.[0] || __('Failed to rename Business Manager'))
  },
})
function renameBM() {
  renameBmResource.submit({
    business_id: props.business.business_id,
    name: bmName.value,
  })
}

const updateInfoResource = createResource({
  url: 'crm.facebook_ads.api.update_business_info',
  onSuccess() {
    toast.success(__('Business info updated'))
  },
  onError(e) {
    toast.error(e.messages?.[0] || __('Failed to update business info'))
  },
})
function saveInfo() {
  updateInfoResource.submit({
    business_id: props.business.business_id,
    timezone_id: timezone.value,
    vertical: vertical.value,
  })
}

const renameAccountResource = createResource({
  url: 'crm.facebook_ads.api.rename_ad_account',
  onSuccess() {
    toast.success(__('Ad account renamed'))
    showRename.value = false
    accounts.reload()
  },
  onError(e) {
    toast.error(e.messages?.[0] || __('Failed to rename ad account'))
  },
})
function doRenameAccount() {
  renameAccountResource.submit({
    ad_account_id: renameTarget.value,
    name: renameValue.value,
  })
}

const spendResource = createResource({
  url: 'crm.facebook_ads.api.get_spend',
  onSuccess(d) {
    toast.success(__('Spend ({0}): {1}', [d.date_preset, d.spend]))
  },
  onError(e) {
    toast.error(e.messages?.[0] || __('Failed to fetch spend'))
  },
})

function accountOptions(acc) {
  return [
    {
      label: __('Rename'),
      icon: 'edit-2',
      onClick: () => {
        renameTarget.value = acc.ad_account_id
        renameValue.value = acc.account_name || ''
        showRename.value = true
      },
    },
    {
      label: __('Spend last 7 days'),
      icon: 'trending-up',
      onClick: () =>
        spendResource.submit({
          ad_account_id: acc.ad_account_id,
          date_preset: 'last_7d',
        }),
    },
    {
      label: __('Spend last 30 days'),
      icon: 'trending-up',
      onClick: () =>
        spendResource.submit({
          ad_account_id: acc.ad_account_id,
          date_preset: 'last_30d',
        }),
    },
  ]
}

// Facebook ad account status codes → readable labels.
const STATUS = {
  1: 'Active',
  2: 'Disabled',
  3: 'Unsettled',
  7: 'Pending review',
  8: 'Pending settlement',
  9: 'Grace period',
  100: 'Pending closure',
  101: 'Closed',
}
function accountStatusLabel(s) {
  return STATUS[Number(s)] || s || '—'
}

// Graph API returns monetary amounts as strings in the currency's minor unit.
function money(value, currency) {
  if (value === undefined || value === null || value === '') return '—'
  const num = Number(value) / 100
  if (Number.isNaN(num)) return value
  try {
    return new Intl.NumberFormat(undefined, {
      style: 'currency',
      currency: currency || 'USD',
    }).format(num)
  } catch {
    return `${num.toFixed(2)} ${currency || ''}`
  }
}

watch(
  () => props.business,
  (b) => {
    bmName.value = b.business_name || ''
    timezone.value = b.timezone || ''
    vertical.value = b.vertical || ''
  },
)
</script>
