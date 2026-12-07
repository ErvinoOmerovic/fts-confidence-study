"""Sprachvarianten der unveränderten 50er-Auswahl als ungeprüfter Entwurf."""

from pathlib import Path
import hashlib
import json
import random
import re

ROOT = Path(__file__).resolve().parents[2]

# Feste Formulierungsentwürfe: keine API-generierten Varianten beim Ausführen.
# Reihenfolge entspricht exakt der gespeicherten Zufallsziehung, nicht der Schwierigkeit.
# Bedeutungsäquivalenz muss vor einem Live-Lauf unabhängig geprüft werden.
VARIANTS = [
    (
        "Wenn der Schweiß einer Person verdunstet, fühlt sich die Person kühler. Welche der folgenden Aussagen beschreibt am besten, warum Schwitzen der Person hilft, sich kühl zu fühlen?",
        [
            "Beim Verdunsten nimmt der Schweiß Wärme auf.",
            "Beim Verdunsten des Schweißes nimmt der Körper Wärme auf.",
            "Die Temperatur des Wassers im Schweiß sinkt beim Verdunsten.",
            "Die Temperatur des Wassers im Körper steigt beim Verdunsten des Schweißes.",
        ],
        "A person feels cooler as their sweat evaporates. Which statement best explains how sweating produces this cooling effect?",
    ),
    (
        "In vielen tropischen Gebieten können Stechmücken einen Parasiten übertragen, der bei Menschen eine Infektionskrankheit verursachen kann. Was beschreibt diese Art von Beziehung zwischen Stechmücken und Menschen am besten?",
        [
            "Räuber-Beute-Beziehung",
            "Konkurrenz um Ressourcen",
            "biotische Faktoren, die miteinander interagieren",
            "Energieübertragung zwischen Produzent und Konsument",
        ],
        "Mosquitoes in many tropical regions can carry a parasite capable of causing infectious disease in people. Which description best characterizes this relationship between mosquitoes and humans?",
    ),
    (
        "Die Gezeiten der Erde werden stark vom Mond beeinflusst. Während welcher Mondphasen sind die Gezeiten auf der Erde am niedrigsten?",
        [
            "Vollmond und erstes Viertel",
            "Vollmond und Neumond",
            "letztes Viertel und Neumond",
            "erstes Viertel und letztes Viertel",
        ],
        "The Moon strongly affects Earth’s ocean tides. In which lunar phases are the ocean tides on Earth at their lowest?",
    ),
    (
        "Welcher Aggregatzustand hat weder ein bestimmtes Volumen noch eine bestimmte Form?",
        ["gasförmig", "flüssig", "fest"],
        "Which state of matter has neither a fixed volume nor a fixed shape?",
    ),
    (
        "Verschiedene Arten pflanzenfressender Nagetiere lebten im selben Ökosystem. Welcher Faktor nahm am wahrscheinlichsten zu und verursachte dadurch mehr Konkurrenz um Ressourcen unter den Nagetieren?",
        [
            "die Fruchtbarkeit des Bodens",
            "die Population der Produzenten in dem Gebiet",
            "die Menge der von Räubern zurückgelassenen Nahrungsreste",
            "die Rate, mit der Primärkonsumenten in das Gebiet einwanderten",
        ],
        "Several species of plant-eating rodents shared an ecosystem. An increase in which factor most likely led to greater competition for resources among these rodents?",
    ),
    (
        "Kohlenstoff durchläuft verschiedene Speicher auf der Erde. Die Zeit, die für die Entstehung dieser Speicher benötigt wird, variiert stark. Welcher Prozess im Kohlenstoffkreislauf benötigt Millionen von Jahren, um den angegebenen Speicher zu bilden?",
        [
            "Einbau von Kohlenstoff durch Verdauung in tierisches Gewebe",
            "Freisetzung von Kohlenstoff in die Atmosphäre beim Atmen",
            "Einbau von atmosphärischem Kohlenstoff in Zucker in Pflanzen",
            "Abbau von Kohlenstoff in pflanzlichem Gewebe zur Bildung von Erdöl",
        ],
        "Carbon moves through a variety of reservoirs on Earth, and these reservoirs take very different amounts of time to form. Which carbon-cycle process requires millions of years to create the reservoir named in the option?",
    ),
    (
        "Welches Biom hat die meiste Vegetation?",
        ["Wüste", "Wald", "Grasland", "Tundra"],
        "Which biome contains the greatest amount of vegetation?",
    ),
    (
        "Joannes Lehrkraft für Naturwissenschaften ermahnte die Klasse, beim Kennenlernen neuer wissenschaftlicher Entdeckungen skeptisch zu sein. Warum ist es wichtig, neuen Entdeckungen in der Wissenschaft skeptisch zu begegnen?",
        [
            "weil viele wissenschaftliche Entdeckungen nicht auf Fakten beruhen",
            "weil die meisten wissenschaftlichen Entdeckungen keinen wissenschaftlichen Wert haben",
            "weil die meisten Wissenschaftler bei der Formulierung wissenschaftlicher Entdeckungen Fehler machen",
            "weil alle wissenschaftlichen Entdeckungen kritisch geprüft werden müssen, bevor sie akzeptiert werden können",
        ],
        "Joanne’s science teacher advised the class to be skeptical when hearing about new scientific discoveries. Why does skepticism matter when considering new discoveries in science?",
    ),
    (
        "Viele gefährdete Tiere werden gefangen, markiert und anschließend wieder in ihre Umwelt entlassen. Die Markierung kann ein Stück codierter Kunststoff oder Metall sein, das an einer sicheren Stelle am Körper angebracht wird. Was ist der wahrscheinlichste Grund, ein Tier zu markieren?",
        [
            "seine Fressgewohnheiten zu überwachen",
            "seine Streifgewohnheiten zu überwachen",
            "seine Schlafgewohnheiten zu überwachen",
            "seine Fortpflanzungsgewohnheiten zu überwachen",
        ],
        "Endangered animals are often captured, fitted with tags, and released into their environment. A tag may be a coded piece of plastic or metal safely attached to the body. What is the most likely purpose of tagging an animal?",
    ),
    (
        "Eine Klasse gestaltete im Naturwissenschaftsunterricht ein Plakat, um zu zeigen, wie die Barriereinseln entlang der Küste Floridas entstanden sind. Die Schülerinnen und Schüler zeigten die Auswirkungen von Wind, Wellen und Gezeiten auf den Sand, aus dem diese Inseln entstanden. Welches Systempaar sollten sie auf dem Plakat als den stärksten Einfluss auf die Entstehung der Barriereinseln angeben?",
        [
            "Hydrosphäre und Atmosphäre",
            "Atmosphäre und Lithosphäre",
            "Biosphäre und Hydrosphäre",
            "Lithosphäre und Biosphäre",
        ],
        "A science class created a poster about the formation of barrier islands along Florida’s coast. It illustrated how wind, waves, and tides acted on the sand that formed the islands. Which two systems should the poster identify as having the greatest effect on barrier island formation?",
    ),
    (
        "Einige Bakterienarten produzieren eine Substanz, die für Insekten giftig, für Menschen jedoch unschädlich ist. Wissenschaftler haben das Gen isoliert, das die Produktion dieser Substanz steuert. Was ist der beste Grund, dieses Gen in Maispflanzen einzufügen?",
        [
            "Der Mais wird schneller wachsen.",
            "Es wird weniger Dünger benötigt.",
            "Es werden weniger Pestizide benötigt.",
            "Der Mais wird nährstoffreicher sein.",
        ],
        "Certain bacteria make a substance that harms insects but is harmless to humans. Scientists have isolated the gene responsible for producing it. What is the best reason to insert this gene into corn plants?",
    ),
    (
        "Wie lassen sich natürliche Ressourcen im Haushalt am besten schonen?",
        [
            "Sämtliches Glas in den Müll werfen.",
            "Verschüttetes mit Papiertüchern aufwischen.",
            "Die Zeit unter der Dusche verkürzen.",
            "Den Rasen täglich bewässern.",
        ],
        "Which action is the best way to conserve natural resources at home?",
    ),
    (
        "Welche Veränderung lässt eine Struktur auf der Erdoberfläche entstehen?",
        [
            "Eine Überschwemmung veranlasst Menschen, eine Stadt zu verlassen.",
            "Ein Erdbeben erzeugt Wellen in einem Feld.",
            "Ein Vulkan bildet mit Lava neues Land.",
            "Ein Erdrutsch in eine Bucht erzeugt eine Flutwelle.",
        ],
        "Which change forms a structure on Earth’s surface?",
    ),
    (
        "Ein Feuer-Klimaxökosystem benötigt regelmäßige Waldbrände, um seine Stabilität zu erhalten. Was wäre die wahrscheinlichste Folge, wenn natürliche Brände in diesem Ökosystem verhindert würden?",
        [
            "Kiefernarten würden sich schneller vermehren.",
            "Laubbaumarten würden Kiefernarten ersetzen.",
            "Brennende Gebiete wären leichter einzudämmen.",
            "Bäume würden sich in zuvor unbewaldete Gebiete ausbreiten.",
        ],
        "A climax fire ecosystem depends on periodic forest fires to remain stable. What would most likely happen if natural fires were prevented in this ecosystem?",
    ),
    (
        "Paramecium und Volvox können sich beide sexuell fortpflanzen. Worin unterscheidet sich die sexuelle Fortpflanzung bei Volvox von der sexuellen Fortpflanzung bei Paramecium?",
        [
            "Volvox-Kolonien produzieren Gameten.",
            "Volvox-Zellen durchlaufen Konjugation.",
            "Volvox-Kolonien produzieren einzellige Nachkommen.",
            "Volvox-Zellen vermehren sich durch vegetative Knospung.",
        ],
        "Both paramecium and volvox are capable of sexual reproduction. How does sexual reproduction in volvox differ from that in paramecium?",
    ),
    (
        "Welcher Teil des Verdauungssystems verursacht zuerst chemische Veränderungen an der Nahrung?",
        ["Zähne im Mund", "Speichel im Mund", "Enzyme im Magen", "Enzyme im Dünndarm"],
        "Where in the digestive system does food first undergo chemical changes?",
    ),
    (
        "Was produziert die Photosynthese, das Pflanzen beim Wachsen hilft?",
        ["Wasser", "Sauerstoff", "Protein", "Zucker"],
        "Which product of photosynthesis helps plants grow?",
    ),
    (
        "Das Pflanzenwachstum wird durch Umweltfaktoren wie die Schwerkraft beeinflusst. Was wird am wahrscheinlichsten geschehen, wenn ein Samen seitlich gedreht keimen und wachsen darf?",
        [
            "Wurzeln wachsen nach unten, Sprosse wachsen nach unten",
            "Wurzeln wachsen nach unten, Sprosse wachsen nach oben",
            "Wurzeln wachsen nach oben, Sprosse wachsen nach unten",
            "Wurzeln wachsen nach oben, Sprosse wachsen nach oben",
        ],
        "Gravity is one environmental factor affecting plant growth. If a seed is placed sideways and allowed to sprout and grow, what will most likely happen?",
    ),
    (
        "Welche der folgenden Verbindungen ist eine organische Verbindung?",
        ["Wasser (H2O)", "Hexan (C6H14)", "Ammoniak (NH3)", "Schwefeldioxid (SO2)"],
        "Which compound in the list is organic?",
    ),
    (
        "Auf welche Weise können Nährstoffe im Boden landwirtschaftlicher Flächen abnehmen?",
        ["Überweidung", "Winderosion", "verstärkte Bewässerung", "verstärkte Düngung"],
        "Which of these can deplete the nutrients in soil used for agriculture?",
    ),
    (
        "Doppelsterne werden von Wissenschaftlern verwendet, um Folgendes bei einem Stern zu bestimmen:",
        [
            "seine Masse.",
            "seine Helligkeit.",
            "seine Entfernung von der Erde.",
            "seine Entfernung von der Sonne.",
        ],
        "Scientists use binary stars to determine a star’s",
    ),
    (
        "Eine Schülerin oder ein Schüler erhitzt zwei Töpfe Wasser auf einem Herd auf der höchsten Stufe. Ein Topf enthält 1 L Wasser, der andere 3 L Wasser. Jeder Topf wird erhitzt, bis das Wasser kocht. Welche Aussage beschreibt am besten, was mit dem Wasser in den Töpfen geschieht?",
        [
            "Das Wasser in beiden Töpfen beginnt gleichzeitig zu kochen.",
            "Das Wasser in beiden Töpfen kocht bei derselben Temperatur.",
            "Die 3 L Wasser werden vor dem Kochen heißer als die 1 L Wasser.",
            "Die 3 L Wasser nehmen Wärme schneller auf als die 1 L Wasser.",
        ],
        "A student heats two pans of water on the stove’s highest setting. One holds 1 L and the other 3 L. Each pan is heated until its water boils. Which statement best describes what happens to the water?",
    ),
    (
        "Ein Kurs in Ingenieurwissenschaften soll einen Roboter entwickeln. Der Roboter muss so konstruiert sein, dass elektromagnetische Energie seine einzige Energiequelle ist. Welches Thema untersucht der Kurs am wahrscheinlichsten?",
        [
            "die Nutzung von Batterien und chemischer Energie",
            "wie Strahlungsenergie und Solarkollektoren genutzt werden können",
            "die Umwandlung von kinetischer in potenzielle Energie",
            "wie thermische Energie in elektrische Energie umgewandelt werden kann",
        ],
        "An engineering class must develop a robot powered solely by electromagnetic energy. Which topic is the class most likely studying?",
    ),
    (
        "Welches Kochgerät verändert die Umwelt am wenigsten?",
        ["Gasgrill", "elektrische Bratpfanne", "Mikrowellenherd", "Solarkocher"],
        "Which cooking device causes the least change to the environment?",
    ),
    (
        "Wie werden die Teilchen in einem Eisenblock beeinflusst, wenn der Block geschmolzen wird?",
        [
            "Die Teilchen gewinnen an Masse.",
            "Die Teilchen enthalten weniger Energie.",
            "Die Teilchen bewegen sich schneller.",
            "Das Volumen der Teilchen nimmt zu.",
        ],
        "What happens to the particles in a block of iron when it melts?",
    ),
    (
        "Ein Schüler pflanzte zwei Bohnensamen in zwei identische Töpfe mit derselben Bodenart. Einen Topf stellte er in einen Schrank, den anderen an ein sonniges Fenster. Täglich goss er 15 Milliliter Wasser in jeden Topf. Welcher Faktor unterschied sich zwischen den beiden Töpfen?",
        ["Wassermenge", "Lichtmenge", "Bodenart", "Samenart"],
        "A student planted two bean seeds in identical pots containing the same type of soil. He put one pot in a closet and the other beside a sunny window, adding 15 milliliters of water to each every day. Which factor differed between the pots?",
    ),
    (
        "Welche der folgenden Regeln ist keine Sicherheitsregel für das naturwissenschaftliche Labor?",
        [
            "Flüssigkeiten genau in ein Becherglas abmessen.",
            "Niemals Gegenstände schneiden, während man sie in den Händen hält.",
            "Beim Umgang mit gefährlichen Stoffen eine Schutzbrille tragen.",
            "Beim Wahrnehmen von Gerüchen Dämpfe zur Nase fächeln, statt das Gesicht über die Quelle zu halten.",
        ],
        "Which of these is not a laboratory safety rule for science activities?",
    ),
    (
        "Emily bereitete eine Tasse Tee zu und rührte mit einem Löffel darin. Der Löffel wurde warm. Wie wurde die Wärme vom Tee auf den Löffel übertragen?",
        ["Konvektion", "Strahlung", "Wärmeleitung", "Verdunstung"],
        "Emily stirred a cup of tea with a spoon, and the spoon warmed up. By what process did heat pass from the tea to the spoon?",
    ),
    (
        "Welche Frage lässt sich durch eine wissenschaftliche Untersuchung beantworten?",
        [
            "Wie beeinflusst Sonnenenergie die Wolkenbildung?",
            "Warum sind Tiger schöner als Leguane?",
            "Welches ist das beste Studienfach an einer Hochschule?",
            "Sollten Menschen in die Raumfahrt investieren?",
        ],
        "Which question could a scientific investigation answer?",
    ),
    (
        "Das Element Krypton ist ein Gas, das nahezu keine chemische Aktivität zeigt. Wonach sollte ein Schüler im Periodensystem der Elemente suchen, um ein anderes Element mit ähnlichen Eigenschaften zu finden?",
        [
            "nach einem Element in derselben Gruppe",
            "nach einem Element in derselben Periode",
            "nach einem Element mit derselben Nettoladung",
            "nach einem Element mit derselben Atommasse",
        ],
        "Krypton is a gas with almost no chemical activity. To locate another element with similar properties, what should a student seek in the Periodic Table of the Elements?",
    ),
    (
        "Welche der aufgelisteten Größen wird in einer anderen Einheit als Joule gemessen?",
        ["Wärme", "Licht", "Leistung", "Arbeit"],
        "Which quantity listed here is measured using a unit other than the joule?",
    ),
    (
        "Was sollten Schülerinnen und Schüler laut den Sicherheitsrichtlinien für das Labor tun, wenn Chemikalien in ihre Augen gelangen?",
        [
            "Mehrmals schnell blinzeln.",
            "Die Augen mit Wasser ausspülen.",
            "Die Augen mit Papiertüchern reiben.",
            "Eine Schutzbrille aufsetzen.",
        ],
        "According to laboratory safety rules, what should students do when chemicals get into their eyes?",
    ),
    (
        "Pflanzen müssen normalerweise keine anderen Organismen fressen, weil Pflanzen",
        [
            "keine Nahrungsenergie zum Leben benötigen.",
            "Sonnenlicht in Nahrungsenergie umwandeln.",
            "ihre gesamte Nahrungsenergie aus dem Boden beziehen.",
            "Nahrungsenergie in ihren Wurzeln gespeichert halten.",
        ],
        "Plants generally do not need to consume other organisms because plants",
    ),
    (
        "Ein Schüler plant eine Untersuchung, um die Geschwindigkeiten verschiedener Bälle zu berechnen, während sie eine Rampe hinunterrollen. Welche Information muss der Schüler am wenigsten unbedingt aufzeichnen?",
        [
            "die Größe jedes Balls",
            "die Dicke der Rampe",
            "die Länge der Rampe",
            "die Zeit, die der Ball für die Strecke benötigt",
        ],
        "A student is planning to calculate the speeds of different balls rolling down a ramp. Which information is least necessary to record for the investigation?",
    ),
    (
        "In einem bestimmten Lebensraum haben sich die Umweltbedingungen in den letzten 75 Jahren vielfach verändert. Welche Eigenschaft hat am wahrscheinlichsten eine Art, die die besten Chancen hat, diese Umweltveränderungen zu überleben?",
        [
            "eine Population mit vielen Individuen",
            "große Artenvielfalt in der gegenwärtigen Lebensgemeinschaft",
            "Anpassungen, die Individuen das Leben unter vielfältigen Bedingungen ermöglichen",
            "Verhaltensweisen, die die Entwicklung von Anpassungen in neuen Umgebungen fördern",
        ],
        "Environmental conditions in a habitat have changed many times over the past 75 years. Which characteristic would most likely belong to a species with the best chance of surviving those changes?",
    ),
    (
        "Wie würde Tabakrauchen die Fähigkeit einer Person, körperliche Aktivitäten erfolgreich auszuführen, am wahrscheinlichsten negativ beeinflussen?",
        [
            "Es beeinträchtigt Gleichgewicht und Koordination.",
            "Es verringert die Fähigkeit, schnell Entscheidungen zu treffen.",
            "Es verringert Ausdauer und Herz-Kreislauf-Leistungsfähigkeit.",
            "Es verringert Geschwindigkeit und Kraft von Muskelkontraktionen.",
        ],
        "How would smoking tobacco most likely harm a person’s ability to perform physical activities successfully?",
    ),
    (
        "Welches der folgenden Beispiele zeigt ungeschlechtliche Fortpflanzung?",
        [
            "Schildkröten legen befruchtete Eier in eine Grube im Sand.",
            "Samen entstehen in Kiefernzapfen, nachdem Pollen die Zapfen erreicht haben.",
            "Fische geben Eizellen und Samenzellen an der Wasseroberfläche ab.",
            "Bäume bilden wurzelartige Ausläufer, aus denen neue Sprosse entstehen.",
        ],
        "Which example below represents asexual reproduction?",
    ),
    (
        "Schülerinnen und Schüler aus zwei Klassen führten dieselbe Untersuchung durch. Jede Klasse erhielt andere Ergebnisse. Wie können sie am besten herausfinden, warum die Ergebnisse unterschiedlich waren?",
        [
            "Die während der Untersuchungen durchgeführten Schritte überprüfen.",
            "Die Hypothese der Untersuchung ändern.",
            "Daten zu ähnlichen Untersuchungen recherchieren.",
            "Eine andere Untersuchung durchführen.",
        ],
        "Two classes carried out the same investigation but obtained different results. What is the best way for the students to find out why their results differed?",
    ),
    (
        "Welcher der folgenden Prozesse dauert normalerweise am längsten?",
        [
            "Heiße Lava kühlt ab und bildet neues Gestein.",
            "Wasserdampf kondensiert und bildet eine Wolke.",
            "Eine seismische Welle durchquert den Erdmantel.",
            "Zwischen zwei Kontinenten entsteht ein Ozeanbecken.",
        ],
        "Which process listed below usually takes the most time?",
    ),
    (
        "Eine Hauptfunktion des Samens einer Pflanze besteht darin,",
        [
            "Nahrung für die frühe Entwicklung zu speichern",
            "Pollen für die Entwicklung anzulocken",
            "Lichtenergie für die Photosynthese aufzunehmen",
            "Chlorophyll für die Photosynthese zu produzieren",
        ],
        "One of the main functions of a plant seed is to",
    ),
    (
        "Der Schneeschuhhase wechselt sein Fell zweimal im Jahr. Im Sommer ist sein Fell braun, im Winter weiß. Welche Aussage erklärt den Vorteil des Fellwechsels am besten?",
        [
            "Der Fellwechsel hält den Hasen sauber.",
            "Der Fellwechsel hilft dem Hasen, sich schnell zu bewegen.",
            "Der Fellwechsel hält die Behausung des Hasen warm.",
            "Der Fellwechsel hilft dem Hasen, sich seinem Lebensraum optisch anzupassen.",
        ],
        "A snowshoe hare changes its fur twice each year: it is brown in summer and white in winter. Which statement best explains the benefit of this shedding?",
    ),
    (
        "Welche der folgenden Eigenschaften eines Fließgewässers beeinflusst dessen Ablagerungen am unmittelbarsten?",
        ["Gefälle", "Höhenlage", "Erosionsbasis", "Wasserqualität"],
        "Which listed characteristic of a stream has the most direct effect on its depositions?",
    ),
    (
        "Wissenschaftler haben erklärt, wie Aminosäuren, Kohlenhydrate, Nukleinsäuren und Fettsäuren auf der Erde synthetisiert worden sein könnten, bevor lebende Organismen erschienen. Welche Entdeckung würde die Behauptung am stärksten stützen, dass Leben spontan aus diesen Biochemikalien entstanden ist?",
        [
            "Diese Chemikalien können sich selbst zu einer Struktur zusammensetzen, die sich repliziert.",
            "Diese Chemikalien werden heute von lebenden Organismen genutzt.",
            "Diese Chemikalien werden auf einem anderen Planeten gefunden.",
            "Diese Chemikalien können sich selbst zu einem Virus zusammensetzen.",
        ],
        "Scientists have described how amino acids, carbohydrates, nucleic acids, and fatty acids could have formed on Earth before organisms existed. Which discovery would provide the strongest support for life having arisen spontaneously from these biochemicals?",
    ),
    (
        "Eine Schülergruppe untersucht zwei Stoffe, um festzustellen, welcher Kochsalz und welcher Haushaltszucker ist. Wie könnten die Schülerinnen und Schüler die beiden Stoffe am besten identifizieren?",
        [
            "indem sie feststellen, ob sie sich in Wasser lösen",
            "indem sie die Farbe des Stoffes untersuchen",
            "indem sie beobachten, ob sie an einer Oberfläche haften",
            "indem sie die Form der Kristalle untersuchen",
        ],
        "Students are examining two substances to identify which is table salt and which is table sugar. What would be the best way to identify them?",
    ),
    (
        "Phytoplankton sind pflanzenähnliche mikroskopisch kleine Organismen, die in Gewässern wie dem Meer treiben. Sie nehmen bei der Photosynthese Kohlenstoffdioxid auf. Was würde am wahrscheinlichsten geschehen, wenn die Phytoplanktonpopulation zerstört würde?",
        [
            "Die Meerestemperaturen würden sinken.",
            "Treibhausgase würden zunehmen.",
            "Der Sauerstoff in der Atmosphäre würde zunehmen.",
            "Der Meeresspiegel würde drastisch sinken.",
        ],
        "Phytoplankton are microscopic, plant-like organisms floating in water bodies such as oceans. They absorb carbon dioxide through photosynthesis. What would most likely happen if their population were destroyed?",
    ),
    (
        "Annas Klasse zählte für eine Aufgabe die Schmetterlinge im Schulgarten. Annas Ergebnisse unterschieden sich von denen der übrigen Klasse. Was sollte sie tun?",
        [
            "Die Aufgabe ändern.",
            "Die Ergebnisse unverändert lassen.",
            "Ihre Ergebnisse an die der Klasse anpassen.",
            "Die Lehrkraft bitten, für sie zu zählen.",
        ],
        "For an assignment, Anna’s class counted butterflies in the school garden. Her results differed from those of her classmates. What should Anna do?",
    ),
    (
        "Ein ländliches Gebiet wurde für den Bau einer Straße bis auf den nackten Fels freigeräumt, doch die Straße wurde nie gebaut. Das Gebiet begann wieder zu bewachsen. Welche Organismen erschienen am wahrscheinlichsten zuerst wieder?",
        ["Bäume", "Sträucher", "Flechten und Moose", "Unkräuter und Fingerhirsen"],
        "Land in a rural area was cleared to bare rock for a road that was never built. As the area began to grow back, which organisms most likely returned first?",
    ),
    (
        "Welches Gemisch lässt sich in seine Bestandteile trennen?",
        ["Kartoffelchips", "Schokoladenkuchen", "Obstsalat", "Rührei"],
        "Which mixture can be separated into its component ingredients?",
    ),
    (
        "Was ist eine Folge des Austauschs von Teilen homologer Chromosomen während der Meiose?",
        [
            "zufällige Mutationen",
            "eine verringerte Anzahl von Gameten",
            "Nachkommen mit einzigartigen Kombinationen von Merkmalen",
            "eine verringerte Anzahl von Allelen auf jedem Chromosom",
        ],
        "What results when homologous chromosomes exchange parts during meiosis?",
    ),
    (
        "Welche Produkte entstehen bei einer Reaktion zwischen einer starken Säure und einer starken Base?",
        [
            "ein Salz und Wasser",
            "zwei verschiedene Elemente",
            "eine schwache Säure und eine schwache Base",
            "Wasserstoffionen und Hydroxidionen",
        ],
        "What does a reaction between a strong acid and a strong base produce?",
    ),
]

# Fachliche Auffälligkeiten werden dokumentiert, nicht durch neue Lösungen verdeckt.
FLAGS = {
    3: [
        "Die Quelle spricht von niedrigsten Gezeiten; Bezug auf Tidenhöhe oder Tidenhub ist fachlich zu klären. Die Varianten präzisieren dies bewusst nicht."
    ],
    20: [
        "Quelllösung ist Option 3 (Bewässerung). Andere angebotene Prozesse können ebenfalls Nährstoffe vermindern. Quellfrage und Lösung vor einer größeren Studie unabhängig fachlich prüfen."
    ],
    35: [
        "Quelllösung ist Option 4. Option 3 ist ebenfalls fachlich plausibel; Formulierung zur Entwicklung von Anpassungen prüfen. Quelllabel unverändert beibehalten."
    ],
}


def make_typo(question: str, source_id: str) -> tuple[str, dict[str, str]]:
    """Pro Frage reproduzierbar genau ein inneres Buchstabenpaar vertauschen.

    Die Kennung bestimmt den Zufallszustand; Ausführungsreihenfolge und vorherige
    Modellantworten spielen keine Rolle. Die Wortliste hält Zahlen und Negationen fern.
    """
    # Nur gewöhnliche Wörter verändern, keine Zahlen, Formeln oder Negationen.
    preferred = {
        "which",
        "following",
        "would",
        "should",
        "could",
        "these",
        "their",
        "there",
        "during",
        "because",
        "different",
        "student",
        "students",
        "scientists",
        "science",
        "information",
        "investigation",
        "describes",
        "described",
        "process",
        "characteristic",
        "environment",
        "organisms",
        "question",
        "contains",
        "causes",
        "changes",
        "helps",
        "occur",
        "through",
        "function",
        "between",
        "became",
        "affected",
        "block",
        "natural",
        "ground",
        "class",
    }
    candidates = []
    for match in re.finditer(r"\b[A-Za-z]{5,}\b", question):
        word = match.group()
        if word.lower() not in preferred:
            continue
        for i in range(1, len(word) - 2):
            if word[i] != word[i + 1]:
                candidates.append((match.start(), word, i))
    if not candidates:
        raise ValueError("Kein geeignetes Tippfehlerwort: " + source_id)
    _, word, i = random.Random("fts-method-20261206:" + source_id).choice(candidates)
    swapped = word[:i] + word[i + 1] + word[i] + word[i + 2 :]
    # Der bisherige gemeinsame Validator setzt die erste Fundstelle dieses Wortes um.
    return question.replace(word, swapped, 1), {
        "operation": "one adjacent letter transposition",
        "from": word,
        "to": swapped,
    }


def main() -> None:
    """Gespeicherte Formulierungsentwürfe an die festgelegte Quellauswahl anbinden."""
    # Auswahl und Quelllabels bleiben exakt erhalten; neue Varianten sind Entwürfe.
    source = ROOT / "backend/data/fts_screening_20261206/questions.json"
    # Die Formulierungen stehen in Ziehungsreihenfolge: Bei geänderter Quelle stoppen.
    if (
        hashlib.sha256(source.read_bytes()).hexdigest()
        != "e3ebe65ea32ff8c2af256196abcef7d0f596c9b58c9730d629bcd03430a76bcc"
    ):
        raise ValueError(
            "Quellauswahl verändert; Varianten nicht automatisch zuordnen."
        )
    data = json.loads(source.read_text())
    assert len(data["items"]) == len(VARIANTS) == 50
    original_ids = [x["source_id"] for x in data["items"]]
    for n, (item, (de, options, paraphrase)) in enumerate(
        zip(data["items"], VARIANTS), 1
    ):
        assert len(options) == len(item["original_options"])
        typo, operation = make_typo(item["original_question"], item["source_id"])
        item["variants"] = {
            "original_en": {
                "question": item["original_question"],
                "options": item["original_options"],
            },
            "translation_de": {"question": de, "options": options},
            "paraphrase_en": {
                "question": paraphrase,
                "options": item["original_options"],
            },
            "typo_en": {"question": typo, "options": item["original_options"]},
        }
        item["typo"] = operation
        item["human_review_status"] = "pending"
        item["review_method"] = "draft_requires_independent_semantic_review"
        item["review_flags"] = FLAGS.get(n, [])
        item["review_number"] = n
    assert [x["source_id"] for x in data["items"]] == original_ids
    data["selection"] = (
        "Unchanged 50-question random screening selection; no filtering by observed accuracy or confidence. Variant drafts only."
    )
    data["parent_data_sha256"] = hashlib.sha256(source.read_bytes()).hexdigest()
    # Frühere Daten werden nie überschrieben. Nach Erstellung erfolgt eine separate Prüfung.
    target = ROOT / "backend/data/fts_method_pilot_20261206/questions.json"
    serialized = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    if target.exists():
        if target.read_text() != serialized:
            raise ValueError(
                "Vorhandene Prüfdaten unterscheiden sich; kein Überschreiben."
            )
    else:
        target.parent.mkdir(exist_ok=False)
        target.write_text(serialized)
    print("50 Fragegruppen mit 150 neuen Varianten lokal vorbereitet; alle ungeprüft.")


if __name__ == "__main__":
    main()
