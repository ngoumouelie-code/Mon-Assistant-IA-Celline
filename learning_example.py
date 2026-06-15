from learner import Learner


learner = Learner("data/learning.db")
learner.remember_path("travail", r"C:\Users\moi\Work")
learner.remember_alias("range", "organise")
learner.record_success("organize")

print(learner.normalize_text("range le dossier téléchargements"))
print(learner.resolve_path_alias("travail"))
learner.close()
