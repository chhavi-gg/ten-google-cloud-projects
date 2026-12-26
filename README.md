# Ten Google Cloud Projects

![Ten projects from keeping old versions of a file to a notice board app](docs/cover.jpg)

Ten small projects, from keeping old versions of a file to a notice board with AI. **Try them all with no Google Cloud account and no cost**: they run on a pretend Google Cloud on your own computer. When you're ready, the same code runs on the real one.

| Before you start | |
| --- | --- |
| **Who it's for** | Beginners who want to learn Google Cloud by building, without the fear of a bill |
| **Know first** | Simple Python, such as steps 1 to 4 of [Python for AI](https://github.com/chhavi-gg/python-for-ai-step-by-step) |
| **Why it matters** | Reading about Google Cloud services is confusing. Building one small thing with each makes it clear what they are for |
| **At the end** | Ten working projects, and a clear idea of what each service does |
| **Time and cost** | 30 to 90 minutes each. Free on your computer. The real cloud may cost money |

## Start

You need [Python](https://www.python.org/downloads/) 3.10 or newer.

```bash
git clone https://github.com/chhavi-gg/ten-google-cloud-projects.git
cd ten-google-cloud-projects
python -m pip install -r requirements.txt
python try_projects.py 1
```

## Basic

### 1. Keep old versions

![How it works](docs/1.jpg)

```bash
python try_projects.py 1
```

**You learn:** Turn on versions before you need them, and delete old ones by rule so they don't cost money forever. [Read the code](01_file_cabinet)

**On real Google Cloud:** `python 01_file_cabinet/app.py save plan.txt YOUR-BUCKET`

### 2. A habit streak

![How it works](docs/2.jpg)

```bash
python try_projects.py 2
```

**You learn:** Use the day as the document's name, and ticking twice still counts once. [Read the code](02_habits)

**On real Google Cloud:** `python 02_habits/app.py walk`

### 3. Your first function

![How it works](docs/3.jpg)

```bash
python try_projects.py 3
```

**You learn:** Code can run with no server. It starts when someone calls it, and stops when nobody does. [Read the code](03_first_function)

**On real Google Cloud:** Deploy `reading_time`

## Middle

### 4. A live poll

![How it works](docs/4.jpg)

```bash
python try_projects.py 4
```

**You learn:** Two people voting at once can lose a vote. A transaction makes sure both count. [Read the code](04_live_poll)

**On real Google Cloud:** Deploy `poll`

### 5. Read a sign

![How it works](docs/5.jpg)

```bash
python try_projects.py 5
```

**You learn:** The answer comes with how sure it is. Show people the words that need a second look. [Read the code](05_read_signs)

**On real Google Cloud:** `python 05_read_signs/app.py sign.png`

### 6. Sign-ups that never get lost

![How it works](docs/6.jpg)

```bash
python try_projects.py 6
```

**You learn:** Let one part take the message and another do the work. If it comes twice, count it once. [Read the code](06_sign_ups)

**On real Google Cloud:** Deploy both functions, see below

### 7. Ask big data, safely

![How it works](docs/7.jpg)

```bash
python try_projects.py 7
```

**You learn:** BigQuery charges by what it reads. Measure for free first, then set a hard limit. [Read the code](07_big_data)

**On real Google Cloud:** `python 07_big_data/app.py moon`

## Advanced

### 8. Translate a menu

![How it works](docs/8.jpg)

```bash
python try_projects.py 8
```

**You learn:** Let AI do the words, and let code prove the prices didn't change. [Read the code](08_menu)

**On real Google Cloud:** `python 08_menu/app.py 08_menu/menu.txt French`

### 9. A refund agent

![How it works](docs/9.jpg)

```bash
python try_projects.py 9
```

**You learn:** Put the rules in code, not in the prompt. Then nobody can talk the agent into breaking them. [Read the code](09_refund_agent)

**On real Google Cloud:** `python 09_refund_agent/app.py "My lamp from order A12 arrived broken"`

### 10. A notice board

![How it works](docs/10.jpg)

```bash
python try_projects.py 10
```

**You learn:** Everything together: a page, a database, AI and a daily limit. When the AI isn't sure, a person decides. [Read the code](10_notice_board)

**On real Google Cloud:** Deploy `board`, see below

## Use the real Google Cloud

1. **Set a [budget alert](https://docs.cloud.google.com/billing/docs/how-to/budgets) first.** It warns you, but it doesn't stop the spending.
2. [Make a new project](https://console.cloud.google.com/projectcreate) just for this, with billing on.
3. Install the [gcloud CLI](https://docs.cloud.google.com/sdk/docs/install), then sign in and turn on what these projects use:

```bash
gcloud auth login
gcloud config set project YOUR-PROJECT
gcloud auth application-default login
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com firestore.googleapis.com pubsub.googleapis.com eventarc.googleapis.com vision.googleapis.com aiplatform.googleapis.com
gcloud firestore databases create --location=asia-south1
```

4. Tell Python which project it is. On Mac or Linux: `export GOOGLE_CLOUD_PROJECT=YOUR-PROJECT`. In PowerShell: `$env:GOOGLE_CLOUD_PROJECT = "YOUR-PROJECT"`.

**Where it says Deploy**, open that project's folder and run this in one line, with the function's name after `--function`. It prints an address that anyone can open:

```bash
gcloud run deploy my-app --source . --function reading_time --base-image python313 --region asia-south1 --allow-unauthenticated --max-instances 3 --set-env-vars GOOGLE_CLOUD_PROJECT=YOUR-PROJECT
```

**Project 6** has two functions. Make the topic, deploy `sign_up` as above with the name `sign-up`, then deploy `welcome` privately and connect it. Here `NUMBER` is your project number, from `gcloud projects describe YOUR-PROJECT`:

```bash
gcloud pubsub topics create sign-ups
gcloud run deploy welcome --source . --function welcome --base-image python313 --region asia-south1 --no-allow-unauthenticated --set-env-vars GOOGLE_CLOUD_PROJECT=YOUR-PROJECT
gcloud run services add-iam-policy-binding welcome --region asia-south1 --member serviceAccount:NUMBER-compute@developer.gserviceaccount.com --role roles/run.invoker
gcloud eventarc triggers create welcome --location asia-south1 --destination-run-service welcome --destination-run-region asia-south1 --event-filters type=google.cloud.pubsub.topic.v1.messagePublished --transport-topic projects/YOUR-PROJECT/topics/sign-ups --service-account NUMBER-compute@developer.gserviceaccount.com
```

**Project 10** needs a password for the owner's page. Add `,OWNER_PASSWORD=a-long-one` after the project's name in `--set-env-vars`. To see what's waiting, open `/waiting` with that password in a header called `X-Owner`. To delete notices after 30 days, run `gcloud firestore fields ttls update delete_after --collection-group=notices --enable-ttl`.

**Permission denied?** Newer projects start with fewer rights. Give `NUMBER-compute@developer.gserviceaccount.com` the roles it's missing: `roles/run.builder` to deploy, `roles/datastore.user` for Firestore, `roles/pubsub.publisher` for project 6 and `roles/aiplatform.user` for project 10.

**Delete it when you're done**, or it may keep costing money. This shuts down the whole project, so only do it for one you made just for this:

```bash
gcloud projects delete YOUR-PROJECT
```

## Good to know

- The pretend Google Cloud is one short file, [pretend_google.py](pretend_google.py). It has only the parts these projects use, and it doesn't check permissions. The tests check each call against Google's real packages.
- Nothing has been deployed to a live account yet. If a step fails for you, please open an issue.
- In projects 5 and 7 to 10 the results are written examples until you use the real Google Cloud.
- In project 4, someone who clears their browser can vote again. It's for fun, not for elections.

## Three ideas to try

- **Easy:** Change project 2 to track a habit you want to keep.
- **Medium:** Use project 4 to run a real poll with friends.
- **Harder:** Take one public dataset, ask it three questions with project 7, and keep the cost of each under a limit you choose.

## Where this is used at work

Live data, reliable sign-ups and safe questions to very large tables are everyday parts of a cloud or data engineer's work.

## Next step

Put one of them online with [the cloud path](https://github.com/chhavi-gg/cloud-learning-path). Working with another cloud later? Look up the names in the [Cloud Service Finder](https://chhavi-gg.github.io/cloud-service-finder/). For an exam, see [Cloud AI Certifications](https://github.com/chhavi-gg/cloud-ai-certifications).

## Check your changes

```bash
python -m unittest
```

Next: [Ten Gemini Projects](https://github.com/chhavi-gg/ten-gemini-projects) · [Ten Azure Projects](https://github.com/chhavi-gg/ten-azure-projects) · [MIT licence](LICENSE)
