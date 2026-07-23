<template>
  <SettingsPage
    doctype="CRM Infobip Settings"
    :title="__('Infobip settings')"
    :successMessage="__('Infobip settings updated')"
    class="p-8"
  />
</template>
<script setup>
import SettingsPage from '@/components/Settings/SettingsPage.vue'
</script>
