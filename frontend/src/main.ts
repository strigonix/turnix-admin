import emblem from './brand/strigonix-icon.svg?no-inline';
import { mount } from 'svelte';
import App from './App.svelte';
import './app.css';

const target = document.getElementById('app');
if (!target) throw new Error('App root is missing');
const icon = document.createElement('link');
icon.rel = 'icon';
icon.type = 'image/svg+xml';
icon.href = emblem;
document.head.append(icon);

mount(App, { target });
