from learner import Learner


def main() -> None:
    learner = Learner("learning.db")
    learner.add_alias("range", "organise")
    learner.add_alias("classe", "organise")
    learner.add_preferred_path("mon boulot", r"C:\Work")
    learner.record_success("command", "organise le dossier téléchargements par type")
    print("Exemples ajoutés : alias 'range', alias 'classe', chemin 'mon boulot'.")


if __name__ == "__main__":
    main()
