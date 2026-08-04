<template>
  <div class="flex h-full flex-col gap-6 text-ink-gray-8">
    <!-- Header -->
    <div class="flex justify-between px-2 pt-2">
      <div class="flex flex-col gap-1 w-9/12">
        <h2
          class="flex gap-2 text-xl font-semibold leading-none h-5 items-center"
        >
          {{ __('Business Managers') }}
          <Badge theme="orange" size="sm">Beta</Badge>
        </h2>
        <p class="text-p-base text-ink-gray-6">
          {{
            __(
              'Import and manage your Facebook Ads Business Managers, ad accounts and spend',
            )
          }}
        </p>
      </div>
      <div class="flex item-center space-x-2 w-3/12 justify-end">
        <Button
          :label="__('Import BMs')"
          icon-left="download"
          variant="solid"
          @click="showImport = true"
        />
      </div>
    </div>

    <!-- loading state -->
    <div
      v-if="businesses.loading"
      class="flex mt-28 justify-between w-full h-full"
    >
      <Button :loading="true" variant="ghost" class="w-full" size="2xl" />
    </div>

    <!-- Empty state -->
    <EmptyState
      v-if="!businesses.loading && !businesses.data?.length"
      name="business managers"
      description="Import your Facebook Business Managers to start analysing spend and managing ad accounts."
      icon="briefcase"
    />

    <!-- List -->
    <div
      class="flex flex-col overflow-hidden"
      v-if="!businesses.loading && businesses.data?.length"
    >
      <div class="flex items-center py-2 px-4 text-sm text-ink-gray-5">
        <div class="w-3/6">{{ __('Name') }}</div>
        <div class="w-2/6">{{ __('Business ID') }}</div>
        <div class="w-1/6">{{ __('Verification') }}</div>
      </div>
      <div class="h-px border-t mx-4 border-outline-gray-modals" />
      <ul class="overflow-y-auto px-2">
        <template v-for="(bm, i) in businesses.data" :key="bm.name">
          <li
            class="flex items-center justify-between p-3 cursor-pointer hover:bg-surface-menu-bar rounded"
            @click="() => emit('updateStep', 'detail', bm)"
          >
            <div class="flex flex-col w-3/6 pr-5">
              <div class="text-p-base font-medium text-ink-gray-7 truncate">
                {{ bm.business_name || bm.business_id }}
              </div>
            </div>
            <div class="flex flex-col w-2/6 pr-5">
              <div class="text-p-base text-ink-gray-6 truncate">
                {{ bm.business_id }}
              </div>
            </div>
            <div class="flex items-center justify-between w-1/6">
              <Badge
                :theme="bm.verification_status === 'verified' ? 'green' : 'gray'"
                size="sm"
              >
                {{ bm.verification_status || '—' }}
              </Badge>
              <Button
                icon="refresh-cw"
                variant="ghost"
                :loading="syncing === bm.business_id"
                @click.stop="syncBusiness(bm)"
              />
            </div>
          </li>
          <div
            v-if="businesses.data.length !== i + 1"
            class="h-px border-t mx-2 border-outline-gray-modals"
          />
        </template>
      </ul>
    </div>

    <!-- Import dialog -->
    <Dialog
      v-model="showImport"
      :options="{ title: __('Import Business Managers') }"
    >
      <template #body-content>
        <p class="text-p-sm text-ink-gray-6 mb-3">
          {{
            __(
              'Paste a Facebook access token with the business_management and ads_read permissions. Every Business Manager the token can access will be imported.',
            )
          }}
        </p>
        <FormControl
          type="textarea"
          v-model="accessToken"
          :label="__('Access token')"
          :placeholder="'EAAB...'"
        />
        <ErrorMessage class="mt-2" :message="importResource.error" />
      </template>
      <template #actions>
        <Button
          variant="solid"
          class="w-full"
          :label="__('Import')"
          :loading="importResource.loading"
          @click="importBMs"
        />
      </template>
    </Dialog>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import {
  Button,
  Badge,
  Dialog,
  FormControl,
  ErrorMessage,
  toast,
  createListResource,
  createResource,
} from 'frappe-ui'
import EmptyState from '../../ListViews/EmptyState.vue'

const emit = defineEmits(['updateStep'])

const showImport = ref(false)
const accessToken = ref('')
const syncing = ref(null)

const businesses = createListResource({
  type: 'list',
  doctype: 'Facebook Business Manager',
  cache: 'facebook_business_managers',
  fields: [
    'name',
    'business_id',
    'business_name',
    'verification_status',
    'timezone',
    'vertical',
    'last_synced_at',
  ],
  auto: true,
  orderBy: 'modified desc',
  pageLength: 50,
})

const importResource = createResource({
  url: 'crm.facebook_ads.api.import_businesses',
  onSuccess(data) {
    toast.success(__('Imported {0} Business Manager(s)', [data.length]))
    showImport.value = false
    accessToken.value = ''
    businesses.reload()
  },
  onError(e) {
    toast.error(e.messages?.[0] || __('Failed to import Business Managers'))
  },
})

function importBMs() {
  if (!accessToken.value) {
    toast.error(__('Please enter an access token'))
    return
  }
  importResource.submit({ access_token: accessToken.value })
}

const syncResource = createResource({
  url: 'crm.facebook_ads.api.sync_business',
  onSuccess(data) {
    syncing.value = null
    toast.success(__('Synced {0} ad account(s)', [data.count]))
    businesses.reload()
  },
  onError(e) {
    syncing.value = null
    toast.error(e.messages?.[0] || __('Failed to sync Business Manager'))
  },
})

function syncBusiness(bm) {
  syncing.value = bm.business_id
  syncResource.submit({ business_id: bm.business_id })
}
</script>
