import dash from './en/dash'
import myday from './en/myday'
import handover from './en/handover'
import tasks from './en/tasks'
import sched from './en/sched'
import env from './en/env'
import harvest from './en/harvest'
import fert from './en/fert'
import inv from './en/inv'
import exp from './en/exp'
import inc from './en/inc'
import purch from './en/purch'
import contacts from './en/contacts'
import pg from './en/pg'
import pests2 from './en/pests2'
import members from './en/members'
import fmx from './en/fmx'
import breed from './en/breed'
import bd from './en/bd'
import experiments from './en/experiments'
import reports from './en/reports'
import price from './en/price'
import enumDict from './en/enum'
import farm from './en/farm'

export default {
  dash, myday, handover, tasks, sched, env, harvest, fert, inv, exp, inc, purch, contacts, pg, pests2, members,
  fmx, breed, bd, experiments, reports, price, farm,
  enum: enumDict,
  app: { badge: 'SQLite database', name: 'Tomato Greenhouse', langZh: '中文' },
  appMsg: {
    sessionInvalid: 'Your session is no longer valid, please sign in again',
    sessionExpired: 'Your session has expired, please sign in again',
    networkUnstable: 'Network is unstable, please try again later',
    timeout: 'Request timed out, please check the signal in the greenhouse and retry',
    networkFailed: 'Network connection failed, please check the signal and retry',
    serverError: 'The server ran into a problem, please try again later',
    forbidden: 'You do not have permission to do this',
    videoTooLarge: 'Video exceeds 100MB, please compress or split it and retry'
  },
  common: {
    save: 'Save', cancel: 'Cancel', delete: 'Delete', edit: 'Edit',
    close: 'Close', confirm: 'Confirm', language: 'Language', create: 'Create', note: 'Note'
  },
  nav: {
    login: 'Login', dashboard: 'Overview', myday: 'My Day', handover: 'Handover / Daily Log',
    members: 'Members', batchdetail: 'Batch Detail', tasks: 'Tasks', schedule: 'Scheduling',
    environment: 'Environment', pests: 'Pest Alerts', spraycalc: 'Spray Calculator', pesticides: 'Pesticides',
    playground: 'Model Lab', breeding: 'Breeding', fertigation: 'Fertigation', fertilizer: 'Fertilizer Mixes',
    harvest: 'Harvest', plots: 'Plots', forecast: 'Forecast', audit: 'Audit Log',
    expenses: 'Expenses', income: 'Income', inventory: 'Inventory', purchase: 'Purchase List',
    experiments: 'Experiments', contacts: 'Contacts', reports: 'Reports', price: 'Market Prices',
    short: { batchdetail: 'This Batch' }
  },
  navSub: {
    dashboard: 'Income and production management for one tomato greenhouse',
    myday: "Today's work, what is missing and my records",
    handover: 'Shift handover, daily progress and notes for tomorrow',
    members: 'Create and manage member accounts and permissions',
    batchdetail: 'Variety, growth forecast and records of the current batch',
    tasks: 'Today todos, overdue reminders and standard planting plans',
    schedule: 'Calendar of who works today, linked to tasks and handover',
    environment: 'Daily temperature & humidity records, GDD and vent reminders',
    pests: 'Risk assessment, scouting records, spraying and safe intervals',
    spraycalc: 'Dilution / per-mu / active ingredient / ppm conversions',
    pesticides: 'Common pesticides: mode of action, targets and key usage',
    playground: 'TOMGRO / TOMSIM tomato growth model playground (standalone)',
    breeding: 'Traits, crosses, offspring segregation and breeding routes',
    fertigation: 'Irrigation & fertilization records, mixing and nutrient summary',
    fertilizer: 'Soil recipes in kg/mu; hydroponic samples for reference',
    harvest: 'Yield by variety and grade, with pack-out and per-mu stats',
    plots: 'Sections, plant counts, area and rotation records',
    forecast: 'Weekly yield and revenue forecast from history and harvests',
    audit: 'Who changed what, and when',
    expenses: 'Rent, supplies, labour, utilities and other costs',
    income: 'Tomato sales and yield',
    inventory: 'Supplies in/out and stock levels',
    purchase: 'Per-batch supply templates and shortage lists',
    experiments: 'Trial plans and treatment arrangement',
    contacts: 'Workers, supply shops and safety officers',
    reports: 'Cost, profit and input-output analysis',
    price: 'Beijing daily wholesale/retail vegetable prices'
  },
  mobile: {
    title: 'All Features',
    overview: 'Home', today: 'Today', tasks: 'Tasks', environment: 'Env',
    pests: 'Pests', harvest: 'Harvest', more: 'More'
  },
  topbar: {
    createFarm: '＋ Create Farm', noFarm: 'No farm assigned yet, contact your administrator',
    settings: 'Farm Settings', batchEnded: ' (ended)',
    batchTip: 'Open batch detail to switch / start new / close the batch',
    changePassword: 'Change Password', logout: 'Log Out', account: 'Account'
  },
  routerMsg: {
    connFailed: 'Connection failed, please check your network and retry',
    adminOnly: 'This page is for administrators only'
  },
  login: {
    brand: 'Tomato Greenhouse', brandSub: 'FARM MANAGEMENT',
    heroTitle1: 'One greenhouse,', heroTitle2: 'clearly tracked.',
    heroSub: 'From planting to harvest: books, tasks, environment, pests and sales forecast in one place.',
    feature1: 'Income, credit sales and per-batch accounting',
    feature2: 'Daily tasks and standard planting plans',
    feature3: 'Greenhouse temperature, humidity and growing-degree-days',
    feature4: 'Pest scouting, spraying and safe harvest intervals',
    feature5: 'Harvest & sales, yield forecast and reports',
    pill1: 'One greenhouse', pill2: 'Mobile & desktop', pill3: 'Your data stays yours',
    welcome: 'Welcome back', welcomeSub: 'Sign in to keep managing your tomato greenhouse',
    username: 'Username', password: 'Password', remember: 'Remember username',
    loginBtn: 'Sign In', loggingIn: 'Signing in…',
    fillBoth: 'Please enter username and password', loginFailed: 'Login failed',
    foot: 'Accounts are created by the administrator; contact them to reset a password',
    security: 'Rate-limited login · Data stays on your farm',
    setup: 'First deploy? Run create_admin.py in the backend folder to create an admin.',
    demoTitle: 'Demo data:',
    demoHint: 'demo / demo1234 (admin), demo_worker / demo1234 (member). For production, delete the demo DB and create real accounts with create_admin.py.'
  }
}