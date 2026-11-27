import { Alert, Container, Stack } from "@mantine/core";
import { PageHeader } from "../../components/PageHeader";
import { ModulationsTabContent } from "./panels/ModulationsTabContent";
import { useRunPageState } from "./useRunPageState";

export function BenchmarkPage() {
  const {
    cancelDefinitionEdit,
    createDefinition,
    createErr,
    createModulations,
    createMsg,
    creatingDefinition,
    creatingModulations,
    creationProblems,
    definitionName,
    definitionProblems,
    definitionSystemText,
    editingDefinitionName,
    editDefinition,
    existingVariants,
    loadErr,
    modulationBenchmarkOptions,
    modulationBenchmarks,
    modulationDefinitionDetails,
    modulationSeeds,
    modulationSeedsText,
    modulationSteps,
    newModulationName,
    options,
    setDefinitionName,
    setDefinitionSystemText,
    setModulationBenchmarks,
    setModulationSeedsText,
    setModulationSteps,
  } = useRunPageState();

  return (
    <Container size="xl" py="lg">
      <Stack gap="lg">
        <PageHeader
          title="Benchmarks"
          subtitle="Manage modulation definitions and create benchmark variants."
        />

        {loadErr && <Alert color="red">{loadErr}</Alert>}
        <ModulationsTabContent
          options={options}
          createErr={createErr}
          createMsg={createMsg}
          definitionName={definitionName}
          definitionSystemText={definitionSystemText}
          editingDefinitionName={editingDefinitionName}
          definitionProblems={definitionProblems}
          creatingDefinition={creatingDefinition}
          modulationBenchmarkOptions={modulationBenchmarkOptions}
          modulationBenchmarks={modulationBenchmarks}
          modulationSteps={modulationSteps}
          modulationSeeds={modulationSeeds}
          modulationSeedsText={modulationSeedsText}
          newModulationName={newModulationName}
          existingVariants={existingVariants}
          creationProblems={creationProblems}
          creatingModulations={creatingModulations}
          modulationDefinitionDetails={modulationDefinitionDetails}
          onDefinitionNameChange={setDefinitionName}
          onDefinitionSystemTextChange={setDefinitionSystemText}
          onCancelDefinitionEdit={cancelDefinitionEdit}
          onEditDefinition={editDefinition}
          onCreateDefinition={createDefinition}
          onModulationBenchmarksChange={setModulationBenchmarks}
          onModulationStepsChange={setModulationSteps}
          onModulationSeedsTextChange={setModulationSeedsText}
          onCreateModulations={createModulations}
        />
      </Stack>
    </Container>
  );
}
