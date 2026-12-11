<script setup lang="ts">
import { Link, useForm, usePage } from "@inertiajs/vue3";
import { computed, ref, watch } from "vue";
import FlashMessage from "../../Components/FlashMessage.vue";
import LanguageSwitcher from "../../Components/LanguageSwitcher.vue";
import ThemeToggle from "../../Components/ThemeToggle.vue";
import AppButton from "../../Components/Ui/AppButton.vue";
import AppCheckbox from "../../Components/Ui/AppCheckbox.vue";
import HoneypotField from "../../Components/Ui/HoneypotField.vue";
import TurnstileWidget from "../../Components/Ui/TurnstileWidget.vue";
import AppInput from "../../Components/Ui/AppInput.vue";
import AppLogo from "../../Components/Ui/AppLogo.vue";
import Icon from "../../Components/Ui/Icon.vue";
import PasswordChecks from "../../Components/Ui/PasswordChecks.vue";
import type { PageProps } from "../../types";
import { email, required, strongPassword } from "../../utils/validation";

type Side = "login" | "register";
// `allow_signup`: el registro está abierto (lo permite el servidor y nadie lo pausó); si no, solo hay inicio de sesión.
const props = defineProps<{ next?: string; password_updated?: boolean; allow_signup?: boolean; side?: Side; turnstile_site_key?: string }>();
const page = usePage<PageProps>();
const errors = computed(() => page.props.errors);

const side = ref<Side>(props.allow_signup && props.side === "register" ? "register" : "login");
watch(
  () => [props.side, props.allow_signup] as const,
  ([next, open]) => (side.value = open && next === "register" ? "register" : "login"),
);
const flipped = computed(() => side.value === "register");

const login = useForm({ email: "", password: "" });
function submitLogin() {
  const query = props.next ? `?next=${encodeURIComponent(props.next)}` : "";
  login.post(`/login${query}`, { onFinish: () => login.reset("password") });
}

const register = useForm({ name: "", email: "", password: "", accept_terms: false, website: "", turnstile: "" });
const turnstile = ref<InstanceType<typeof TurnstileWidget>>();
function submitRegister() {
  register.post("/register", {
    onFinish: () => {
      register.reset("password");
      turnstile.value?.reset();
    },
  });
}

// Ejemplos neutros: valen igual en cualquier idioma, así que no se traducen.
const EXAMPLE = { name: "Carla Gómez", email: "carla@example.com", password: "Blue#Vault47" };
const tabClass = (active: boolean) => (active ? "font-bold text-brand-ink" : "text-ink-2 hover:text-ink");
</script>

<template>
  <main class="flex min-h-screen items-center justify-center px-4 py-6 md:py-10">
    <div class="grid w-full max-w-[960px] overflow-hidden rounded-2xl border-2 border-edge bg-raised shadow-hard-xl md:grid-cols-2">
      <!-- Panel de marca (solo escritorio): cambia de color y de mensaje con el lado -->
      <aside class="relative hidden overflow-hidden border-r-2 border-edge md:block" aria-hidden="true">
        <div class="absolute inset-0 flex flex-col justify-between bg-brand p-10 text-brand-ink transition-opacity duration-700" :class="flipped ? 'opacity-0' : 'opacity-100'">
          <div class="flex items-center gap-2.5 font-display text-xl font-bold"><AppLogo class="h-8 w-8" /> DocVault</div>
          <div>
            <p class="font-display text-4xl font-bold leading-[1.05] tracking-tight">{{ $_("Your important documents, always at hand.") }}</p>
            <ul class="mt-6 space-y-3 text-sm font-medium">
              <li class="flex items-center gap-2.5"><Icon name="check" class="h-5 w-5 rounded-md border-2 border-edge bg-surface p-0.5 text-ink" />{{ $_("Categories and tags to find everything") }}</li>
              <li class="flex items-center gap-2.5"><Icon name="check" class="h-5 w-5 rounded-md border-2 border-edge bg-surface p-0.5 text-ink" />{{ $_("Reminders on every note") }}</li>
              <li class="flex items-center gap-2.5"><Icon name="check" class="h-5 w-5 rounded-md border-2 border-edge bg-surface p-0.5 text-ink" />{{ $_("A 30-day trash in case you make a mistake") }}</li>
            </ul>
          </div>
          <div class="relative h-40">
            <span class="absolute left-0 top-8 h-32 w-28 -rotate-6 rounded-xl border-2 border-edge bg-sticker-identity p-3 font-display text-xs font-bold text-sticker-ink shadow-hard">{{ $_("Identity") }}</span>
            <span class="absolute left-28 top-0 h-32 w-28 rotate-3 rounded-xl border-2 border-edge bg-sticker-legal p-3 font-display text-xs font-bold text-sticker-ink shadow-hard">{{ $_("Legal") }}</span>
            <span class="absolute left-56 top-9 h-32 w-28 -rotate-2 rounded-xl border-2 border-edge bg-sticker-health p-3 font-display text-xs font-bold text-sticker-ink shadow-hard">{{ $_("Health") }}</span>
          </div>
        </div>
        <div class="absolute inset-0 flex flex-col justify-between bg-pop p-10 text-pop-ink transition-opacity duration-700" :class="flipped ? 'opacity-100' : 'opacity-0'">
          <div class="flex items-center gap-2.5 font-display text-xl font-bold"><AppLogo class="h-8 w-8" /> DocVault</div>
          <div>
            <p class="font-display text-4xl font-bold leading-[1.05] tracking-tight">{{ $_("Start in a minute, no hassle.") }}</p>
            <ul class="mt-6 space-y-3 text-sm font-medium">
              <li class="flex items-center gap-2.5"><Icon name="check" class="h-5 w-5 rounded-md border-2 border-edge bg-surface p-0.5 text-ink" />{{ $_("Create your account in a minute") }}</li>
              <li class="flex items-center gap-2.5"><Icon name="check" class="h-5 w-5 rounded-md border-2 border-edge bg-surface p-0.5 text-ink" />{{ $_("Upload your first document") }}</li>
              <li class="flex items-center gap-2.5"><Icon name="check" class="h-5 w-5 rounded-md border-2 border-edge bg-surface p-0.5 text-ink" />{{ $_("Get reminders before things expire") }}</li>
            </ul>
          </div>
          <div class="relative h-40">
            <span class="absolute left-0 top-8 h-32 w-28 -rotate-6 rounded-xl border-2 border-edge bg-sticker-identity p-3 font-display text-xs font-bold text-sticker-ink shadow-hard">{{ $_("Identity") }}</span>
            <span class="absolute left-28 top-0 h-32 w-28 rotate-3 rounded-xl border-2 border-edge bg-sticker-legal p-3 font-display text-xs font-bold text-sticker-ink shadow-hard">{{ $_("Legal") }}</span>
            <span class="absolute left-56 top-9 h-32 w-28 -rotate-2 rounded-xl border-2 border-edge bg-sticker-health p-3 font-display text-xs font-bold text-sticker-ink shadow-hard">{{ $_("Health") }}</span>
          </div>
        </div>
      </aside>

      <section class="flex flex-col gap-4 bg-canvas p-4 sm:p-6">
        <div class="flex items-center justify-between gap-2">
          <div class="flex items-center gap-2 font-display text-lg font-bold md:invisible"><AppLogo class="h-7 w-7" /> DocVault</div>
          <div class="flex items-center gap-2">
            <LanguageSwitcher />
            <ThemeToggle />
          </div>
        </div>
        <FlashMessage />

        <!-- Selector Entrar / Crear cuenta: solo si el registro está abierto -->
        <div v-if="allow_signup" class="relative mx-auto grid w-full max-w-xs grid-cols-2 rounded-xl border-2 border-edge bg-surface p-[3px] shadow-hard" role="group" :aria-label="$_('Sign in or create an account')" data-testid="auth-tabs">
          <span class="absolute inset-y-[3px] left-[3px] w-[calc(50%-3px)] rounded-lg border-2 border-edge bg-brand transition-transform duration-500 ease-[cubic-bezier(0.34,1.35,0.5,1)] motion-reduce:transition-none" :class="flipped ? 'translate-x-full' : ''" aria-hidden="true" />
          <button type="button" class="relative z-10 min-h-10 rounded-lg font-display text-sm" :class="tabClass(!flipped)" :aria-pressed="!flipped" data-testid="tab-login" @click="side = 'login'">{{ $_("Sign in") }}</button>
          <button type="button" class="relative z-10 min-h-10 rounded-lg font-display text-sm" :class="tabClass(flipped)" :aria-pressed="flipped" data-testid="tab-register" @click="side = 'register'">{{ $_("Create account") }}</button>
        </div>

        <div class="dv-flip flex-1">
          <div class="dv-flip-inner h-full motion-reduce:transition-none" :style="{ transform: flipped ? 'rotateY(180deg)' : 'rotateY(0deg)' }">
            <!-- Cara de inicio de sesión -->
            <div class="dv-face rounded-2xl border-2 border-edge bg-raised p-5 shadow-hard-lg sm:p-6" :inert="flipped" :aria-hidden="flipped">
              <h1 class="font-display text-2xl font-bold tracking-tight">{{ $_("Welcome back") }}</h1>
              <p class="mt-1 text-sm text-ink-2">{{ $_("Sign in to your vault.") }}</p>

              <!-- Tras restablecer la contraseña: aviso fijo (un aviso de 7 s se puede perder) -->
              <div v-if="password_updated" class="mt-4 flex items-start gap-3 rounded-xl border-2 border-edge bg-sunken p-3" role="status" data-testid="password-updated">
                <Icon name="check" class="mt-0.5 shrink-0 text-ok" />
                <p class="text-sm">{{ $_("Password updated. Sign in with your new password.") }}</p>
              </div>

              <form class="mt-5 space-y-4" novalidate data-testid="login-form" @submit.prevent="submitLogin">
                <AppInput v-model="login.email" type="email" :label="$_('Email')" autocomplete="email" :placeholder="EXAMPLE.email" :error="errors.email" :rules="[required(), email()]" required />
                <AppInput v-model="login.password" type="password" revealable :label="$_('Password')" autocomplete="current-password" :error="errors.password" :rules="[required()]" required />
                <AppButton type="submit" variant="primary" block :disabled="login.processing" :loading="login.processing">{{ $_("Sign in") }}</AppButton>
                <p class="text-center text-sm"><Link href="/forgot-password" class="inline-flex min-h-11 items-center font-medium text-ink-2 underline-offset-2 hover:text-ink hover:underline md:min-h-0" data-testid="forgot-link">{{ $_("Forgot your password?") }}</Link></p>
              </form>
            </div>

            <!-- Cara de registro (solo existe si el registro está abierto) -->
            <div v-if="allow_signup" class="dv-face dv-face-back rounded-2xl border-2 border-edge bg-raised p-5 shadow-hard-lg sm:p-6" :inert="!flipped" :aria-hidden="!flipped">
              <h2 class="font-display text-2xl font-bold tracking-tight">{{ $_("Create your account") }}</h2>
              <p class="mt-1 text-sm text-ink-2">{{ $_("Your important documents, always at hand.") }}</p>
              <form class="mt-5 space-y-4" novalidate data-testid="register-form" @submit.prevent="submitRegister">
                <AppInput v-model="register.name" :label="$_('Name')" autocomplete="name" :placeholder="EXAMPLE.name" :hint="$_('We use it to greet you in emails.')" :error="errors['register.name']" :rules="[required()]" required />
                <AppInput v-model="register.email" type="email" :label="$_('Email')" autocomplete="email" :placeholder="EXAMPLE.email" :error="errors['register.email']" :rules="[required(), email()]" required />
                <AppInput v-model="register.password" type="password" revealable :label="$_('Password')" autocomplete="new-password" :placeholder="EXAMPLE.password" :error="errors['register.password']" :rules="[required(), strongPassword()]" required />
                <PasswordChecks :value="register.password" />
                <AppCheckbox v-model="register.accept_terms" required :error="errors['register.accept_terms']" data-testid="accept-terms">
                  {{ $_("I accept the") }} <a href="/terms" target="_blank" rel="noopener" class="font-semibold underline" @click.stop>{{ $_("terms of use") }}</a> {{ $_("and the") }} <a href="/privacy" target="_blank" rel="noopener" class="font-semibold underline" @click.stop>{{ $_("privacy policy") }}</a>.
                </AppCheckbox>
                <HoneypotField v-model="register.website" />
                <TurnstileWidget v-if="turnstile_site_key" ref="turnstile" v-model="register.turnstile" :site-key="turnstile_site_key" />
                <AppButton type="submit" variant="primary" block :disabled="register.processing" :loading="register.processing" data-testid="register-submit">{{ $_("Create account") }}</AppButton>
              </form>
            </div>
          </div>
        </div>
      </section>
    </div>
  </main>
</template>
